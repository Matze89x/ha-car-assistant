# Instrukcja obsługi

[🇬🇧 English](guide.md) · [🇩🇪 Deutsch](guide.de.md) · 🇵🇱 Polski

Car Assistant to dziennik pokładowy i pulpit dla twoich samochodów. Wszystko jest wyjaśnione na samej stronie; to jest krótki przegląd.

## Trzy poziomy

Każde ustawienie leży na dokładnie jednym poziomie, więc zawsze wiesz, gdzie szukać. *Ustawienia* mają trzy karty: najpierw samochód, potem ty, potem cała aplikacja.

- **Samochód** – tylko samochód pokazany pod tytułem. Samochód zmieniasz znakiem obok jego nazwy.
    - zdjęcie, wideo, wygląd i ikona
    - kopia zapasowa, archiwizacja i usuwanie
- **Użytkownik** – ty.
    - twoje logowanie: nazwa, hasło, kod blokady i klucze dostępu ([jak to działa](#logowanie-klucze-dostępu-i-kod-blokady))
    - twoje urządzenia i wszystkie twoje powiadomienia (jedna lista dla każdego samochodu)
    - *Ustawienia osobiste*: samochód startowy, wygląd i miękkie stuknięcie (tylko z portem), ile wpisów lista wczytuje naraz (10, 25, 50 lub 100), **aplikacja nawigacyjna**, którą wszędzie otwiera przycisk *Rozpocznij trasę* (Mapy Google, dopóki nie wybierzesz innej) oraz to, czy strony można [powiększać](#powiększanie-na-telefonie) (wyłączone: zostają przy 100 %)
    - linki startowe do [aplikacji internetowej dla każdego samochodu](#aplikacja-internetowa-dla-każdego-samochodu)
- **System** – cała aplikacja, dla każdego samochodu i każdej osoby ([karta po karcie](#karta-system-karta-po-karcie)).
    - jedna karta **Region**: język, data i godzina (kolejność daty, 12 / 24 godziny), **strefa czasowa** (automatyczna = ta z Home Assistant; czas letni i zimowy podążają za nią), jednostki i waluta
    - wygląd, mapa i ceny paliw
    - czujniki w Home Assistant
    - [dostęp MCP](mcp.pl.md)
    - źródła i aktualizacje: jeśli chcesz, codzienne sprawdzanie, czy jest nowy Car Assistant, aktualizacje pakietów i nowe pakiety (kropka u dołu paska bocznego robi się bursztynowa, gdy coś jest nowe)
    - dzienniki, adres aplikacji i kopia zapasowa wszystkiego

## Każda strona wygląda tak samo

Każda strona zaczyna się tym samym nagłówkiem:

- symbol i nazwa strony, a pod nimi nazwa samochodu
- przyciski po prawej (dodaj, edytuj, eksportuj ...). Na telefonie są to okrągłe ikony, na tablecie główny (czerwony) nosi swoje słowo, na szerokim ekranie każdy. Najedź wskaźnikiem na jeden, żeby przeczytać jego nazwę.
- jasnoszare **(?)** wśród nich, zawsze okrągła ikona. Otwiera w nowym oknie miejsce tej instrukcji, które dotyczy strony.

Zaraz pod nagłówkiem, zawsze w tym samym miejscu, jest *kafelek z komunikatami*. Zawiera krótkie wprowadzenie do strony (z ⓘ) i, gdy trzeba, komunikaty: *Zapisano* (zielony, znika), ostrzeżenia (żółte) i błędy (czerwone).

Wszystko inne następuje w tej samej kolejności na każdej stronie, z tymi samymi odstępami.

Małe **(?)** za wieloma nagłówkami ustawień otwiera odpowiednie miejsce tej instrukcji, także w nowym oknie i w języku aplikacji.

**Przyciski.** Mniej ważne działania to jasne przyciski z obrysem. Rząd przycisków zostaje w jednej linii. Tylko jedno główne działanie strony jest przyciskiem wypełnionym.

## Pierwszy start

Krótkie wprowadzenie w **pięciu krokach** oprowadza cię po aplikacji.

1. **Witaj** – wybierz język i wygląd.
2. **Przegląd** – sześć miejsc paska (Pulpit, Przejazdy, Bezpieczeństwo, Mapa, Paliwo, Więcej) i trzy obietnice: wszystko należy do jednego samochodu, nic samo nie trafia do internetu, a to, czego nie potrzebujesz, wyłączasz.
3. **Twój samochód** – wystarczy nazwa. Tablica, paliwo i przebieg są opcjonalne. Możesz też wczytać samochód demo, żeby zobaczyć, jak to wygląda. Całą resztę możesz uzupełnić później, kiedy chcesz: markę, model, rok, identyfikację, dane techniczne, energię i dokumenty.
4. **Z czego chcesz korzystać?** – każda funkcja ma jednolinijkowe objaśnienie i na początku jest włączona. Wyłącz to, czego nie potrzebujesz.
    - Warsztat i Dokumenty to po jednym wierszu.
    - Na samym dole, pod *Dodatki*, stoją wtyczki i integracje, które oferują twoje źródła – oficjalne i te, które dodałeś sam (źródła należą do aplikacji, nie do jednego samochodu) – wszystkie wyłączone, dopóki ich nie zechcesz: na przykład **Home Assistant** (wtyczka, która całkiem prosto wprowadza do samochodu encje integracji, które tam masz), **Kodowanie**, **Dodatek do paliwa** (własny plan dodatków do paliwa; nie jest oferowany samochodowi elektrycznemu) i **Awaria i wypadek** (karta awaryjna do schowka). Pakiet, który wymaga nowszego Car Assistant niż twój, nie jest oferowany.
    - Lista jest czytana z internetu **w chwili otwarcia tego kroku**, więc jest zawsze aktualna; bez połączenia zostaje kopia dostarczona z aplikacją (albo lista znana wcześniej), a notatka o tym mówi, więc wprowadzenie nigdy się nie zatrzymuje. To, co włączysz, jest pobierane na świeżo, gdy przejdziesz dalej. Wcześniej nic nie jest instalowane. Pakiet z własnym kodem czeka na twoje zatwierdzenie na własnej stronie (Więcej → Integracje).
    - **Każdy kolejny samochód** przechodzi przez ten sam krok zaraz po utworzeniu – nie ma obejścia, jest tylko *Dalej* – więc każdy samochód dostaje dokładnie te funkcje i dodatki, których potrzebuje. Samochód jest zapisywany przed tym krokiem, więc *Anuluj* po lewej usuwa go z powrotem razem z wszystkim, co do niego należy, jakby nigdy nie powstał (tylko dopóki samochód jest jeszcze w tym kroku).
5. **Kto może otworzyć Car Assistant?** – tylko wewnątrz Home Assistant albo także z zewnątrz, z logowaniem.

Na końcu strona **zakończenia** proponuje pierwsze kroki: wpisz stan licznika, dodaj tankowanie, zanotuj ostatni serwis, połącz samochód. Te same kroki czekają na pulpicie na liście *Na początek* – razem z danymi pojazdu i terminem.

Wszystko możesz zmienić później. Funkcja, którą wyłączysz, jest tylko ukryta – twoje wpisy zostają.

## Pulpit

Pulpit to strona startowa twojego samochodu. Pokazuje twoje widżety.

**Ułóż go** przez *Dostosuj pulpit*:

- Przesuwaj, ukrywaj i zmieniaj rozmiar widżetów.
- Ołówek widżetu otwiera jego ustawienia, na przykład wygląd licznika przebiegu – albo, dla kafelków *Bezpieczeństwo*, *Warsztat*, *Terminy* i *Wszystkie terminy*, ile mówią.
- *Edytuj wideo lub zdjęcie* otwiera okno obrazu.
- Każda zmiana jest zapisywana od razu. Stuknij w stronę obok widżetów (albo naciśnij Escape), a edycja się kończy. Nie ma niczego do potwierdzania.

**Każdy widżet wygląda tak samo:**

- ikona i tytuł po lewej
- mała notatka (ostatni sygnał samochodu) albo strzałka po prawej
- potem liczba i najwyżej jedna linia. Znaczniki stanu stoją po prawej, tekst po lewej.

*Uwaga*, *Dane pojazdu* i *Pozycja* są zawsze jednym pełnym wierszem. Wszystkie inne widżety mogą być małe albo zajmować pełny wiersz. Niektóre widżety pokazują się tylko wtedy, gdy mają coś do powiedzenia.

- *Dane samochodu na żywo* pokazuje jedną smukłą linię na wartość.
- *Pozycja* pokazuje miejsce, to, czy samochód tu stoi, czy jedzie, mapę i trzy linki do nawigacji.

**Każda rzecz z terminem ma NA PULPICIE JEDNO miejsce** – data nigdy nie jest zadaniem, a zadanie nigdy nie jest datą:

- **Warsztat** pokazuje to, co nadchodzi z twojego planu (zadania z *Konserwacji*): zadanie, które jest pierwsze, z jego dniami lub kilometrami i paskiem pokazującym, jak dużo jego interwału jest zużyte – a tylko gdy są blisko swojego limitu, do dwóch kolejnych. Kilometry są przeliczane na dni w tempie twojego samochodu, więc dni i kilometry stoją w jednej kolejności. Bez planu kafelek wymienia ostatni wpis książki serwisowej. Data nigdy się tu nie pokazuje.
- **Terminy** pokazują tylko daty: najbliższą jako dużą liczbę dni, potem do dwóch kolejnych małych linii – najwyżej trzy. To, co nadchodzi w najbliższych dniach, jest pierwsze. To, co niedawno minęło, następuje potem. To, co spóźnione jest ponad 30 dni, jest odsunięte: nie jest ukryte, to jedna linia *n zaległych* na końcu.
- **Bezpieczeństwo** pokazuje to, co zgłasza samochód: drzwi, okna, zamek i jego komunikaty. Liczą się też aktualne kody usterek z jego najnowszego skanu diagnostycznego, dopóki ten skan nie jest starszy niż 30 dni: gdy nic innego nie jest otwarte, kafelek mówi *n kodów usterek* zamiast *Wszystko w porządku*, a jego liczba jest czerwona, gdy któryś z nich ma status *Stały*, w przeciwnym razie żółta. Od poziomu *Standardowy* wiersz *Skanowanie diagnostyczne* dodaje to, czego nie mówi liczba: *Nowe: n* od poprzedniego skanu, *Nadal są: n* albo – gdy coś innego jest otwarte – *n kodów usterek*. Żadna data nie należy do tego kafelka – także badanie techniczne (MOT / TÜV): każda data jest w *Terminach*.
- **Wszystkie terminy** to jedna lista, która ma wszystko, co ma termin, w tej samej kolejności. Każda linia prowadzi na stronę, na której ta rzecz mieszka. Nowy pulpit jej nie pokazuje – kafelki powyżej mówią to samo; włącz ją w *Dostosuj pulpit*, jeśli lubisz listę nad nimi wszystkimi.

**Ile mówi kafelek:** ołówek kafelków *Bezpieczeństwo*, *Warsztat*, *Terminy* i *Wszystkie terminy* ma ustawienie *Ilość informacji*. Zmiana widać od razu; *Standardowy* to to, co opisano powyżej.

- **Prosty** – to, co najważniejsze: *Bezpieczeństwo* stan (wszystko w porządku, n otwartych albo n kodów usterek), *Warsztat* zadanie, które jest pierwsze, *Terminy* najbliższą datę, *Wszystkie terminy* dwie linie.
- **Szczegółowy** – więcej wierszy: *Bezpieczeństwo* centralny zamek, każde otwarte drzwi i okno oraz każdy komunikat samochodu (najwyżej cztery wiersze); *Warsztat* pierwszych sześć zadań twojego planu, blisko limitu albo nie; *Terminy* do sześciu dat; *Wszystkie terminy* osiem linii. Linia *+ n więcej* mówi, ile jeszcze pominięto.

**Lista *Na początek*** jest na pulpicie samochodu, który ma jeszcze coś do zrobienia. Linia znika na dobre przy pierwszym otwarciu – nie ma niczego do zapisania ani do dokończenia – albo gdy tylko jej krok zostanie wykonany, zależnie od tego, co nastąpi pierwsze:

- *Wpisz stan licznika* znika, gdy znany jest jakikolwiek odczyt.
- *Zeskanuj lub uzupełnij dane pojazdu* znika, gdy w danych pojazdu jest VIN, pierwsza rejestracja albo HSN / TSN. Tam, gdzie skan nie jest zainstalowany na twoim serwerze, linia mówi tylko *Uzupełnij dane pojazdu*.
- *Dodaj pierwsze tankowanie* (samochód, który się ładuje: *Dodaj pierwsze ładowanie*) i *Dodaj wpis serwisowy* są tylko wtedy, gdy ta strona jest włączona. Każda znika wraz z pierwszym wpisem.
- *Dodaj termin – na przykład badanie techniczne* jest tylko wtedy, gdy strona *Terminy* jest włączona. Znika wraz z pierwszym terminem – przypomnienia pochodzą z tej strony.
- *Połącz samochód – zainstaluj wtyczkę* znika, gdy zainstalowana jest wtyczka albo przychodzą wartości na żywo – oraz gdy prowadzisz dziennik ręcznie (jest tankowanie albo wpis serwisowy).
- *Napisz własną wtyczkę – pomoże asystent AI* otwiera w nowym oknie stronę dla autorów wtyczek. *Przeczytaj instrukcję obsługi* otwiera tę instrukcję. Obie stoją pod otwartymi liniami i odchodzą razem z nimi; każda znika też, gdy ją otworzysz.

Gdy każdy krok jest otwarty albo wykonany, cała lista znika – dwie linie, które uczą, razem z nią. Nie ma niczego do wyłączania ani zapisywania.

**Samochód z dwoma rodzajami energii:** pierwsza energia to duża liczba, z zasięgiem. Druga energia to pasek pod nią: bateria hybrydy plug-in (z *zasięgiem na samej baterii*, gdy samochód go zgłasza) albo zbiornik benzyny w samochodzie z przedłużaczem zasięgu – którego bateria jest dużą liczbą.

## Szybki wpis: przebieg i tankowania

Dwie rzeczy, które wpisujesz najczęściej, nie potrzebują **żadnej wtyczki ani maratonu pisania**. Obie działają w samochodzie, który nie jest z niczym połączony.

Mają wartości przychodzić same? [Połącz swój samochód](connect.pl.md) wyjaśnia cztery sposoby krok po kroku, także dla początkujących.

### Zaktualizuj przebieg w pięć sekund

1. Otwórz pulpit swojego samochodu i stuknij licznik przebiegu. Obraca się w pole. (Link do `…/v/<auto>#odometer` otwiera go od razu – używa go lista *Na początek* nowego samochodu.)
2. Wpisz liczbę i naciśnij strzałkę. **Albo** stuknij przycisk aparatu: zrób zdjęcie zestawu wskaźników (wystarczy *dolna* część, gdzie są licznik przebiegu i licznik dzienny) albo wybierz zdjęcie z telefonu.
3. Serwer odczytuje zdjęcie i wpisuje liczbę w pole. Mówi: *Odczytano ze zdjęcia – sprawdź liczbę, zanim zapiszesz*.
4. Spójrz na liczbę i naciśnij strzałkę. Wcześniej nic nie jest zapisywane.

Liczba jest porównywana z ostatnim odczytem. Pojawia się ostrzeżenie, gdy jest niższa albo znacznie wyższa.

- Zdjęcie jest odczytywane **na twoim własnym serwerze** (rozpoznawanie tekstu przez Tesseract, nic nie trafia do internetu) i nigdy nie jest przechowywane.
- Ten sam aparat siedzi w polu *Przebieg* formularza, który dodaje samochód (i kroku 3 wprowadzenia). Zdjęcie wypełnia pole, które pozostaje zaznaczone, dopóki nie nadpiszesz go ręcznie.
- Nowy samochód nie ma jeszcze ostatniego odczytu, więc nie ma z czym porównać liczby. Sprawdź ją, zanim naciśniesz *Dodaj pojazd*.
- Odczyt najpierw patrzy na dolną połowę zdjęcia. Ufa liczbie, która stoi tuż przed *km* (albo *mi*). Licznik dzienny, taki jak *24.5 km* (ma część dziesiętną), i liczby z tarcz (0 ... 260) nie są brane za przebieg.
- Zdjęcie samego małego wyświetlacza też działa.
- Wskazówki do zdjęcia: wyświetlacz w kadrze, bez odbić, widoczna jednostka.
- Dopóki wtyczka zgłasza przebieg, pole jest zablokowane. Nie ma niczego do wpisywania.

![Licznik przebiegu obrócony w pole: zdjęcie zestawu wskaźników zostało odczytane](screenshots/en/odometer-photo.png)

### Zatankuj w trzech stuknięciach

1. Otwórz *Paliwo* i stuknij przycisk plus. (Albo użyj *Na początek → Dodaj pierwsze tankowanie*. Link `…/e/fuel#fuel-add` otwiera formularz.)
2. Stuknij *Skanuj* (otwiera się aparat) albo *Wczytaj plik* (zdjęcie z biblioteki albo paragon w PDF z aplikacji paliwowej lub e-maila). Formularz się wypełnia: **data, stacja, paliwo, ilość, cena za jednostkę, razem** oraz – gdy stacja to wydrukowała (*KM-Stand*, *Przebieg*) – **przebieg**. Wypełnione pola są zaznaczone.
3. Spójrz na zaznaczone pola i zapisz. Ilość × cena = razem jest sprawdzane co do grosza: błędnie odczytana cyfra zostaje znaleziona, brakująca wartość jest wyliczana, a formularz o tym mówi.

- Zdjęcie jest odczytywane **na twoim własnym serwerze** (rozpoznawanie tekstu przez Tesseract, nic nie trafia do internetu) i nigdy nie jest przechowywane. Dodatek ma rozpoznawanie tekstu wbudowane. Przy ręcznej instalacji przyciski pojawiają się, gdy Tesseract jest zainstalowany (z danymi językowymi dla niemieckiego i angielskiego oraz, jeśli aplikacja albo kraj są polskie, dla polskiego).
- Odczyt jest cierpliwy. Gdy pierwsza próba się nie zgadza, próbuje ponownie: z innym układem strony, ostrzejszą i większą kopią, czarno-białą (wyblakły papier termiczny) i z lekko odwróconym zdjęciem (krzywy paragon). Zachowuje najlepszy wynik.
- Przebieg z paragonu jest proponowany tylko wtedy, gdy pasuje do ostatniego odczytu samochodu.
- Zdjęcie dłuższe niż 2600 px jest zmniejszane w twojej przeglądarce przed wysłaniem (serwer i tak sprowadza każde zdjęcie do 2000 px). Duży obraz przesyła się szybko i jest odczytywany tak samo.

![Odczytany paragon paliwowy: formularz jest wypełniony](screenshots/en/fuel-scan.png)

### Wprowadź tankowania z innej aplikacji

Plik CSV z innej aplikacji (Fuelio i inne) można zaimportować w czterech krokach.

1. Otwórz *Paliwo*, naciśnij strzałki w prawym górnym rogu (*Eksport i import*) i wybierz *Importuj CSV*.
2. **Plik:** wybierz plik CSV z drugiej aplikacji (w Fuelio: menu samochodu → *Export* → *CSV*). Plik jest odczytywany na twoim serwerze. Nic jeszcze nie jest zapisane.
3. **Kolumny:** kolumny pliku są wymienione.
    - *Data* i *Ilość* są potrzebne. *Przebieg*, *Cena całkowita*, *Cena za jednostkę*, *Pełny bak*, *Stacja* i *Notatki* są opcjonalne.
    - Dla każdego punktu wybierasz kolumnę, która go zawiera, z przykładową wartością obok wyboru.
    - Car Assistant zgadł z nazw (plik Fuelio jest ustawiony w całości). Zmień to, co jest błędne.
    - Niżej mówisz, w czym plik liczy (kilometry czy mile, litry czy galony – plik Fuelio mówi to sam), w jakiej kolejności zapisane są jego daty (znajdowane samo) i czy wpisy, które już są w dzienniku, są pomijane (włączone).
4. **Importuj:** strona mówi, ile tankowań jest gotowych, ile pominięto i których wierszy nie dało się odczytać. Pokazuje pierwsze wiersze takie, jak zostaną zapisane. *Importuj* je zapisuje. Ostatnia strona mówi, że się udało.

- Ten sam plik można zaimportować dwa razy. Wiersz z tym samym dniem i tą samą ilością (albo tym samym przebiegiem) co wpis, który już jest w dzienniku, jest pomijany.
- Rozumiane są różne formaty dat, przecinki dziesiętne i separatory tysięcy, średniki albo tabulatory między kolumnami i stare pliki Windows.
- Plik z kilkoma tabelami (Fuelio zapisuje pojazd, tankowania i koszty w jednym pliku) jest odczytywany z tabeli tankowań.
- Wszystko jest przechowywane w jednostkach aplikacji (kilometry, litry) i pokazywane w jednostkach z twoich ustawień.

## Dane pojazdu

Dane pojazdu to dowód twojego samochodu: wszystko, co o nim wiesz, w jednym miejscu.

**Co widzisz**

- **Góra:** nazwa, tablica oraz *marka model wersja*. Pod nią małe znaczniki z faktami, których potrzebujesz cały czas: rok, paliwo, moc, skrzynia biegów i przebieg. Jest tam też VIN, z przyciskiem do skopiowania go.
- **Dane**, w grupach. Pokazane jest tylko to, co wypełniłeś.
- **Notatki.**
- **Wyposażenie:** lista tego, co ma twój samochód. Ma dwanaście stałych obszarów (Komfort, Fotele, Obsługa, Światła, Linie i pakiety, Wnętrze, Koła i opony, Technologia i bezpieczeństwo, Nadwozie, Multimedia, Asystenci kierowcy, Szyby i dach). Obszary można przesuwać w górę i w dół, ale nie zmieniać.
    - Każda cecha ma status: *seryjna*, *specjalna*, *doposażona* (niebieski ptaszek) albo *nie zamontowano* (czerwony krzyżyk). Możesz dodać kod, na przykład numer PR.
    - Ołówek zmienia jedną cechę. Tam możesz też przenieść ją do innego obszaru.

**Zmień dane.** Ołówek otwiera formularz. Formularz jest podzielony na pola (*Twój pojazd, Identyfikacja, Techniczne, Energia, Dokumenty i wygląd*) i ma jeden przycisk **Zapisz** w nagłówku strony.

### Pola formularza

Nowy samochód pyta tylko o **podstawy**: *nazwę* (jedyną, która jest obowiązkowa), tablicę, energię i przebieg. Całą resztę dodajesz później, w polach, które się rozwijają:

- **Twój pojazd** – nazwa, tablica, rok, marka, model i **paliwo albo energia**. Jeśli samochód ma dwa rodzaje, tu wybierasz też *drugi rodzaj energii* (patrz [Samochody z dwoma rodzajami energii](#samochody-z-dwoma-rodzajami-energii)).
- **Identyfikacja** – wersja, data produkcji, **pierwsza rejestracja**, typ lub generacja, HSN, TSN i **VIN**.
    - Z pierwszej rejestracji aplikacja szacuje następne badanie techniczne według reguły twojego kraju (*Ustawienia → System → Region → Kraj*): Niemcy – pierwsze po 3 latach, potem co 2; Polska – pierwsze po 3 i 5 latach, potem co roku; Wielka Brytania – pierwsze po 3 latach, potem co roku; i tak dalej. Tam, gdzie kraj nie ma reguły, żadna data nie jest zgadywana. Data, którą wpiszesz sam, zawsze wygrywa.
    - Wpisz VIN sam. Jeśli wtyczka później połączy twój samochód, musi zgłosić dokładnie ten VIN.
- **Techniczne** – silnik, moc, pojemność skokowa, kod silnika i skrzyni, napęd, skrzynia biegów, miejsca, dopuszczalna masa całkowita, specyfikacja i ilość oleju, nadwozie.
- **Energia** – pojemność zbiornika, pojemność baterii, wtyczka AC i DC, akumulator 12 V, *Widok energii* i **poziomy ostrzegawcze**.
- **Dokumenty i wygląd** – kolor, kod lakieru, numery kluczy i notatki.

**Poziomy ostrzegawcze.** Pasek i symbol poziomu paliwa albo baterii robią się żółte, potem czerwone.

- Puste pola oznaczają standard: **żółty przy 25 %, czerwony przy 10 %**.
- Dwie wartości *zasięgu* liczą się tylko wtedy, gdy je wypełnisz. Wygrywa gorsza z dwóch.
- *Widok energii* jest *Automatyczny* (samochody elektryczne mówią „ładowanie”, wszystkie inne „paliwo” – zmieniają się tylko słowa) albo twoim własnym wyborem.

### Zeskanuj dowód rejestracyjny

Przycisk **Skanuj** na górze formularza pojazdu odczytuje dowód rejestracyjny niemieckiego samochodu (*Zulassungsbescheinigung Teil I*, „Fahrzeugschein”) i wypełnia to, co jest w nim napisane.

1. Naciśnij **Skanuj**. Otwiera się okno *Zeskanuj dowód rejestracyjny*.
2. *Skanuj* robi zdjęcie (telefon otwiera aparat). *Wczytaj plik* bierze zdjęcie z biblioteki albo PDF.
3. Gdy odczyt się skończy, okno mówi, co zostało wypełnione.
4. *Zamknij* przenosi cię z powrotem do formularza, do pierwszego pola, które zostało wypełnione.
5. Sprawdź zaznaczone wartości i naciśnij **Zapisz**. Wcześniej nic nie jest zapisywane.

Plik jest odczytywany **na twoim własnym serwerze** (rozpoznawanie tekstu przez Tesseract, nic nie trafia do internetu) i od razu wyrzucany. Nazwisko i adres posiadacza nigdy nie są odczytywane.

![Formularz pojazdu po odczytaniu dowodu: karta skanu i zaznaczone pola](screenshots/en/registration-scan.png)

- **Co wypełnia:** numer rejestracyjny, markę, model, typ (pole D.2), pierwszą rejestrację, HSN, TSN, VIN, nadwozie, paliwo (i drugi rodzaj energii: gaz albo prąd), moc, pojemność skokową, miejsca, dopuszczalną masę całkowitą i kolor.
- **Tylko puste pola.** To, co już jest wpisane, zostaje. (Paliwo nowego samochodu liczy się jako puste, dopóki jakiegoś nie wybierzesz.) Tam, gdzie dowód mówi coś innego, karta wymienia te pola (*niezmienione*). *Użyj wartości z dowodu* przejmuje je, gdy tego chcesz.
- **Zaznaczone pola.** To, co pochodzi z dowodu, ma obramowanie w kolorze akcentu, a grupy z wypełnionymi polami się otwierają. **Żółty** znak mówi, że znalazł to tylko jeden z kilku odczytów – spójrz na te dwa razy.
- **Następne badanie techniczne** (pole X na lewej stronie) jest proponowane jako termin. Z włączonym przełącznikiem po zapisaniu zostaje dodany termin *Przegląd* na ten miesiąc – tylko gdy samochód nie ma jeszcze otwartego terminu badania. Miesiąc odczytany tylko raz jest proponowany z wyłączonym przełącznikiem.

**Dla dobrego wyniku**

- Zrób wszystkie trzy strony na jednym zdjęciu: płasko, w dobrym świetle, bez odbić. Zdjęcie, które leży na boku albo do góry nogami, jest obracane przez aplikację.
- Odczyt jest szacunkiem. Tabela ma linie, papier ma druk zabezpieczający, a zdjęcie ma nierówne światło. Dlatego każda z trzech stron jest obracana do poziomu, oczyszczana z linii i światła, powiększana i odczytywana kilka razy. Liczy się to, w czym odczyty się zgadzają.
- Pole może zostać puste albo mieć błędną cyfrę. **Zawsze sprawdzaj zaznaczone wartości.**
- Zdjęcie dłuższe niż 3000 px jest zmniejszane w twojej przeglądarce przed wysłaniem (drobny druk zostaje czytelny). PDF i mniejsze zdjęcie idą takie, jakie są.
- Bez rozpoznawania tekstu na serwerze karta nie jest pokazywana.

Dowód poniżej jest **zmyślony** – każda wartość jest wymyślona, tak jak ta na obrazku wyżej. Pokazuje rodzaj zdjęcia, do którego przeznaczony jest odczyt (`tools/practice_registration.py` zapisuje takie dowody, patrz [Utrzymanie](maintaining.pl.md)):

![Zmyślony dowód rejestracyjny, sfotografowany](screenshots/en/registration-sample.jpg)

## Ustawienia samochodu

Te cztery karty należą do samochodu pokazanego pod tytułem.

### Ikona samochodu

Własna ikona samochodu. Pokazuje się w menu, na karcie przeglądarki i na ekranie głównym.

### Zdjęcie i wideo samochodu

Do **10 plików na samochód**, zdjęcia i wideo razem. Gdy dodasz jedenasty, najstarszy wypada.

Dokonujesz dwóch wyborów. Oba są zapisywane od razu:

- **Na pulpit** – zdjęcie albo wideo.
    - Wideo odtwarza się raz przy każdej wizycie, a potem zostaje na swoim ostatnim obrazie.
    - Ten obraz jest przechowywany na urządzeniu. Dzięki temu obraz jest zawsze, nawet gdy twój telefon nie uruchamia wideo (na przykład w trybie oszczędzania energii).
    - Stuknij obraz, żeby odtworzyć wideo jeszcze raz. Jeśli nie da się go odtworzyć, stuknięcie mówi dlaczego.
- **Jako zdjęcie samochodu** – używane przy wyborze samochodu i w każdej liście.

Wideo wymaga najpierw zdjęcia.

**Duże obrazy są zmniejszane, zanim zostaną zapisane.**

- Robi to twoja przeglądarka podczas wysyłania obrazu, więc duży obraz (na przykład wycinek 4000 px) przesyła się szybko.
- Najdłuższy bok staje się co najwyżej **1920 px**. (Aplikacja pokazuje samochód co najwyżej około 500 px szerokości, 1500 px na telefonie z bardzo ostrym ekranem.)
- PNG zostaje PNG, ze swoją przezroczystością (wycinek zachowuje swoją poświatę).
- JPEG albo WebP traci swoje dane o położeniu (GPS, aparat).
- Obraz, który jest już mały, jest zachowywany dokładnie taki, jaki był.

### Wygląd samochodu

Własny wygląd samochodu, z własnym kołem kolorów. *Jak w systemie* podąża za wyglądem z ustawień systemu.

### Kopia zapasowa i zarządzanie samochodem

Zrób kopię zapasową tego samochodu, zarchiwizuj go albo usuń. Patrz [Kopie zapasowe](backup.pl.md) i [Archiwizacja i usuwanie](#archiwizacja-i-usuwanie).

## Strony samochodu

Każda część poniżej wyjaśnia jedną stronę i tylko ją. Jeśli wyłączyłeś jakąś stronę, możesz pominąć jej część.

### Przejazdy

**Przejazdy** wymieniają przejazdy, które odbyłeś. Mają cztery karty: *Przejazdy*, *Analiza*, *Liczniki km* i *Odczyty licznika*. Widzisz jedną kartę naraz.

**Karta Przejazdy**

- Przejazdy są wymienione według miesięcy.
- U góry jeden smukły pasek pokazuje ostatnie 30 dni: *30 dni · 14 przejazdów · 300 km · 10:30 h*.
- **Lupa** w prawym górnym rogu otwiera wyszukiwanie. Gdy wyszukiwanie jest włączone, pole zostaje, a lupa się podświetla.
- Stuknij przejazd, żeby otworzyć jego kartę:
    - dystans, czas trwania, prędkość średnia i maksymalna
    - zużycie (oszacowanie ze średniej samochodu; samochód z dwoma rodzajami energii pokazuje oba, w litrach i w kWh na 100 km)
    - trasa na mapie na całą szerokość, pokolorowana według prędkości: niebieski = wolno, zielony i żółty pośrodku, czerwony od 130 km/h. Start i koniec są zaznaczone.
    - twój styl jazdy (wymaga zapisanych pozycji)
- Przejazd wpisany ręcznie pokazuje czas trwania i prędkość średnią z podanych przez ciebie godzin.
- Przejazd, który zapisała wtyczka, ma symbol wtyczki. *Źródło* mówi, kto utworzył przejazd: *Wpisane ręcznie*, *Zapisane przez <nazwa wtyczki> z pozycji samochodu*, *Import GPX* albo *Import CSV*.

**Wprowadzanie i wyprowadzanie przejazdów**

- *Eksportuj* zapisuje plik PDF albo CSV.
- *Importuj GPX* czyta plik GPX. Jeden plik to jeden przejazd.
- *Importuj CSV* wprowadza przejazdy z aplikacji z książką przejazdów, z arkusza albo z eksportu tej aplikacji. Zajmuje trzy kroki:
    1. **Plik:** wybierz plik. Nic jeszcze nie jest zapisane.
    2. **Kolumny:** Car Assistant zgaduje, która kolumna to data, godziny, miejsca, odczyty licznika, dystans, kategoria i cel. Zmień to, co jest błędne. Potrzebna jest data i dystans – albo przebieg na początku i na końcu.
    3. **Importuj:** strona pokazuje, co jest gotowe, co pominięto (jest już w dzienniku przejazdów) i których wierszy nie dało się odczytać. Nic nie jest zapisywane, zanim naciśniesz *Importuj*.
- Ten sam plik dwa razy niczego nie dodaje.

**Karta Liczniki km**

- Licznik km zlicza kilometry od odczytu startowego do dzisiejszego przebiegu – albo do odczytu końcowego, który wpiszesz.
- Używaj go do wszystkiego, co ma własne kilometry: rok leasingu lub ubezpieczenia, rok podatkowy, użytkowanie służbowe od jakiejś daty, wakacyjna podróż.
- Plus w prawym górnym rogu zaczyna nowy licznik, od dziś i dzisiejszego przebiegu.

**Karta Analiza**

- Małe karty na jej górze wybierają przedział czasu.
- Pokazuje liczbę i długość twoich przejazdów oraz ich udział według rodzaju.
- Pokazuje wykres słupkowy długości przejazdów i mapę cieplną dnia tygodnia i pory dnia.
- Pokazuje twój **styl jazdy**: ocenę od 0 do 100 i nazwę (*Szybownik*, *Opanowany*, *Żwawy*, *Dynamiczny* albo *Rajdowiec*), złożoną z pięciu części (gaz, hamowanie, zakręty, płynność i prędkość), każda ze swoim paskiem, wskazówką dla najsłabszej i trendem względem poprzednich 30 dni. Wymaga zapisanych przejazdów z godzinami: dopóki nie ma 3 przejazdów i 15 km, mówi, czego brakuje, zamiast zgadywać. Ten sam pierścień to kafelek *Styl jazdy* na Pulpicie.
- Dla **diesla** pokazuje też **krótkie przejazdy** w osobnym oknie: ile z przejazdów z ostatnich 30 dni było krótkich (poniżej 10 km lub poniżej 15 minut), ile było krótkich jeden po drugim i kiedy była ostatnia długa jazda (co najmniej 25 minut ze stałą prędkością). Silnik diesla, którym jeździ się tylko na krótkich dystansach, nigdy nie nagrzewa się do końca – blok mówi o tym jako o wskazówce, nigdy jako o diagnozie, i podaje radę. Wymaga co najmniej 5 przejazdów w oknie. Ta sama liczba to kafelek *Krótkie przejazdy* na Pulpicie (tylko w dieslu), a w *Ustawienia → Użytkownik → Powiadomienia* (*Głównie krótkie przejazdy*) możesz poprosić o jedną wiadomość tygodniowo – przychodzi tylko w stanie czerwonym.
- Pokazuje też twarde hamowania na 100 km, średnią prędkość w ruchu, udział postoju i prędkość maksymalną.

**Karta Odczyty licznika**

- Każda wartość licznika samochodu, miesiąc po miesiącu. Patrz [Przebieg](#przebieg).

### Bezpieczeństwo

**Bezpieczeństwo** pokazuje to, co twój samochód mówi o sobie w tej chwili. Pokazuje tylko to, co zgłosił samochód. Nic nie jest zgadywane.

Gdy samochód coś zgłasza **i** wtyczka go zeskanowała (albo może), strona ma trzy zakładki: **Przegląd** (dwa duże kafelki: samochód z drzwiami i oknami oraz skan diagnostyczny - obok siebie na tablecie lub komputerze, jeden pod drugim na telefonie, każdy z linkiem *Szczegóły* do swojej zakładki), **Bezpieczeństwo** (wszystko, co samochód zgłasza sam) i **Diagnostyka** (skan jego sterowników). Samochód, który ma tylko jedno z dwóch, pokazuje stronę bez zakładek. Kafelek *Bezpieczeństwo* na stronie głównej liczy też kody usterek najnowszego skanu (młodszego niż 30 dni), a kropka na zakładce *Bezpieczeństwo* świeci dla nich. Zakładka *Diagnostyka* to skan sterowników twojego samochodu; karta *Diagnoza* w *Ustawienia → System* to coś innego, raport o samej aplikacji ([Diagnoza](diagnosis.pl.md)).

- **Samochód z góry.**
    - Otwarte drzwi albo okno są czerwone i wychylone. Reszta zostaje spokojna.
    - Nagłówek mówi, co jest otwarte (*Okno z przodu po lewej otwarte*, albo *3 otwarte* ze znacznikiem dla każdej części) albo *Wszystko zamknięte*.
    - *Centralny zamek* mówi *Zamknięty* albo *Odemknięty*.
    - *Zaktualizowano 5 minut temu* to czas, w którym zgłosił to **samochód**, a nie czas, w którym otworzyłeś stronę. Zaparkowany samochód, który śpi, zachowuje swój ostatni stan. Wiek mówi, jak świeży on jest.
    - Ten kafelek jest tam, gdy tylko samochód zgłosi drzwi, okno albo zamek.
- **Komunikaty pojazdu.** To, co sam samochód mówi, że wymaga uwagi.
    - Każde drzwi i każde okno są wymienione osobno, zamknięte lub otwarte.
    - Kod błędu, taki jak *P0420*, jest pokazany jako karta.
    - Karta pokazuje status, który podaje narzędzie diagnostyczne: *Stały* (jest teraz i nigdy nie zniknął), *Sporadyczny* (przychodzi i odchodzi) albo *Oczekujący*.
    - Pokazuje też, od kiedy komunikat jest, jak często się pojawiał i przy jakim przebiegu. Tę historię aplikacja zapisuje sama.
    - **Serwis** albo **wymiana oleju**, które przypadają w ciągu 30 dni lub 1000 km albo są zaległe, są tu również wymienione.
    - Komunikat, który znika, zostaje przez jakiś czas w *Zapisanych komunikatach* (najnowsze dziesięć).
    - *Brak komunikatów* jest pokazywane tylko wtedy, gdy samochód w ogóle coś zgłasza. Samochód, który nic nie mówi, nie jest uznawany za zdrowy.
- **Skany samochodu** (zakładka *Diagnostyka*). Wtyczka, która potrafi czytać sterowniki (wtyczka w gnieździe diagnostycznym), wysyła cały skan; aplikacja zachowuje najnowsze. **Diagnostykę rozpoczynasz ty:** zakładka pokazuje to, o co poprosiłeś, i nigdy nie podaje starego skanu jako stanu samochodu teraz.
    - Na samej górze stoją kroki, otwarte: *1 Włącz zapłon, 2 Rozpocznij diagnostykę, 3 Zobacz wynik* (a gdy wtyczka potrafi czyścić, *4 Po naprawie: wyczyść i sprawdź ponownie*). Pod nimi kafelek z przyciskiem **Rozpocznij diagnostykę**. Przy wyłączonym zapłonie przycisk czeka i mówi dlaczego.
    - Naciskasz go - to ten sam przycisk, czy nazywa się *Rozpocznij diagnostykę*, czy *Powtórz diagnostykę* - a zakładka pokazuje kręcący się pierścień, aż samochód odpowie (najwyżej dziesięć minut - jeśli nic nie przyjdzie, mówi o tym i znów oferuje przycisk). Wtyczka, która zgłasza postęp, to uzupełnia: najpierw **zegar** w pierścieniu, *Czekam na samochód* - polecenie dociera do samochodu przy jego następnym kontakcie, a zegar odlicza do tej chwili -, potem *Diagnostyka trwa* z tym, co wtyczka właśnie robi (*Odczytuję kody usterek · 3/11*) i, pod kafelkiem, sterowniki, które dotąd znalazła, w miarę ich pojawiania się. Gdy wtyczka mówi, że diagnostyka nic już nie da (brak kontaktu, odmowa, przerwanie, anulowanie), zakładka od razu przestaje czekać i mówi dlaczego. Kroków nie ma, gdy diagnostyka trwa, i nie wracają, gdy jest wynik: drogę już znasz.
    - Wynik: kafelek mówi *2 kody błędów* albo *Nic nie znaleziono*, ze znacznikami dla tego, co jest *nowe*, co *nadal jest* i co *zniknęło* od poprzedniego skanu, oraz przyciskiem *Powtórz diagnostykę*. Pod nim **wartości tej chwili** (napięcie akumulatora, obroty ...), jeśli wtyczka je wysłała.
    - Potem JEDNA karta, *Ostatni odczyt*: każdy sterownik, który odpowiedział, ma własne okno, te z kodami usterek najpierw. Pasek nazywa sterownik i jego identyfikator; gdy wtyczka odczytała z niego dane (model, numer części, oprogramowanie, sprzęt, protokół), pasek otwiera je na prawym końcu. Każdy kod to osobne okno - jego kod, tytuł i stan na pierwszy rzut oka; dotknięcie otwiera wartości z chwili usterki i słowami, co oznacza. Sterownik bez usterki mówi o tym zielonym znaczkiem.
    - Aplikacja sama objaśnia popularne kody, po angielsku lub niemiecku i całkiem bez sieci: tytuł na oknie kodu, a po jego otwarciu co oznacza, co warto wiedzieć (czy zapala kontrolkę, czy ma znaczenie dla badania spalin), możliwe przyczyny (najbardziej prawdopodobne najpierw), objawy i jak trudna jest naprawa. Kod producenta pokazuje tylko swój kod i obszar i mówi, że nie ma opisu – nic nie jest zgadywane. To, co wtyczka mówi słowami, zostaje jako *Szczegół*. Objaśnienia są wskazówką, a nie instrukcją naprawy: kod usterki opisuje objaw, a nie pewną usterkę.
    - Kod, który sterownik **trzyma tylko w pamięci**, gdy usterki teraz nie ma, i kod, który miał poprzedni skan, a ten nie ma, nie są teraz usterką: czekają w **archiwum** u stóp swojego sterownika (zwiniętym; dzień, w którym każdy był widziany ostatnio), więc widać naprawę.
    - Historia skanów to ostatnie okno: starsze skany, najnowszy pierwszy. Dotknięcie pokazuje ten skan, jaki był (oznaczony *Wcześniejsza diagnostyka*, bez dzisiejszych przycisków).
    - Kod, który jest **nowy** od poprzedniego skanu, jest zgłaszany raz wiadomością, jeśli w powiadomieniach włączyłeś *Komunikaty z samochodu*.
    - Jeśli wtyczka potrafi wyczyścić pamięć błędów, każdy sterownik z kodami usterek w wyniku ma wiersz *Kody usterek w pamięci: 2* z przyciskiem *Wyczyść pamięć błędów*. Najpierw pyta okno ostrzeżenia: sterownik, jego kody i co się stanie (kody i zapisy zostaną skasowane, usterka, która nadal istnieje, wróci, testy gotowości badania spalin zaczną się od nowa, nie da się tego cofnąć) - a jego przycisk *Tak, wyczyść* działa dopiero po trzech sekundach. Działa tylko przy włączonym zapłonie i zostawia linię w dzienniku wtyczki. Potem zakładka czeka na następny skan, żeby pokazać, co zostało.
- Lista, w której nic nie ma, to spokojny kafelek z zielonym pierścieniem.

**Nic tam nie ma?** Strona pokazuje tylko to, co zgłasza twój samochód. Jeśli nic nie zgłasza drzwi, okien, zamka ani komunikatów, tej części brakuje. To nie jest usterka samochodu. [Połącz swój samochód](connect.pl.md) wyjaśnia, jak docierają dane.

### Awaria i wypadek

**Awaria i wypadek** jest na chwilę, gdy coś idzie źle. To **integracja, którą dodajesz sam**: jest oferowana w *Integracje → Dodaj* (wymaga Car Assistant 0.7.22 lub nowszego, strona o tym mówi) i nie jest zainstalowana, dopóki nie naciśniesz *Zezwól*. Po zainstalowaniu to jeden wpis w *Więcej* z czterema kartami – *Karta awaryjna*, *Lista kontrolna*, *Kontakty* i *Protokoły* – i jest aktualizowana jak każda integracja.

**Karta Karta awaryjna**

- **Karta awaryjna** zawiera wszystko, czego ktoś potrzebuje, gdy samochód stoi albo miał wypadek: tablicę, numer nadwozia, rodzaj energii, opony, osoby, do których trzeba zadzwonić, i numery alarmowe twojego kraju.
- Nic nie jest wpisywane dwa razy. Samochód pochodzi z danych pojazdu, osoby z *Kontaktów*, numer polisy z kosztów stałych.
- Kafelek na górze mówi, czego jeszcze brakuje. Wymagane są tablica, numer nadwozia, **osoba do powiadomienia** i **ubezpieczyciel z numerem telefonu**; pomoc drogowa jest zalecana. Karta z dziurami jest gorsza niż żadna, więc pobrania pojawiają się dopiero wtedy, gdy wymagane części są na miejscu.
- **Pobierz obraz** daje obraz na ekran blokady albo do twoich zdjęć. **Pobierz PDF** daje jedną stronę do schowka. Oba są tworzone na twoim serwerze; nic nie jest nigdzie wysyłane.
- Każdy numer telefonu na stronie jest przyciskiem, który do niego dzwoni.
- *Region i uwagi* (przycisk na górze, ustawienia integracji) zawiera region (decyduje o numerach alarmowych i listach kontrolnych), opcjonalną **uwagę medyczną** (grupa krwi, alergie, leki) i dowolną notatkę. Uwaga medyczna stoi tylko na karcie, którą wręczasz, i tylko jeśli ją napiszesz.

**Karta Lista kontrolna**

- *Co robić teraz*: po wypadku, przy awarii, przy pożarze i – dla samochodu elektrycznego – przy baterii wysokiego napięcia. Jedna lista naraz, duże kroki, które możesz odhaczać. Odhaczenie jest tylko na chwilę; nic nie jest zapisywane.
- Numery twojego regionu są na końcu każdej listy, a jeden przycisk otwiera protokół tego, co się stało.
- To ogólne wskazówki, nie porada prawna. Przepisy różnią się w zależności od kraju; w razie wątpliwości stosuj się do policji i służb ratunkowych.

**Karta Kontakty**

- Do kogo dzwonić: pomoc drogowa, ubezpieczyciel, warsztat i osoba do powiadomienia. Osoby są na karcie pierwsze.

**Karta Protokoły**

- Jeden protokół na wypadek, awarię, szkodę albo kradzież: data i miejsce, co się stało twoimi słowami, druga strona z tablicą i ubezpieczycielem, świadkowie, numer sprawy policji i numer szkody. Status przechodzi od *Otwarte* przez *Zgłoszone* do *Załatwione*.

**Regiony są danymi pakietu.** Są cztery: *Międzynarodowo*, *Europa*, *Niemcy* i *Polska* (Niemcy i Polska opierają się na Europie, Europa na Międzynarodowo; to, co region nazywa, zastępuje to, na czym się opiera), w tylu językach, w ilu napisał autor, z angielskim jako językiem zapasowym. Nowy kraj przychodzi z aktualizacją pakietu. Zobacz [Regiony karty awaryjnej](emergency.pl.md), żeby dodać swój. Wpisy *Kontaktów* i *Protokołów* są, tak jak w każdej integracji, częścią kopii zapasowej pojazdu i może je czytać wtyczka tego samego samochodu ([Integracje](integrations.pl.md)).

### Mapa

**Mapa** to jedna duża mapa. Pokazuje twój samochód i, jeśli pozwolisz, twoją własną pozycję.

- **Samochód** jest narysowany w swojej ostatniej pozycji. Porusza się, gdy strona jest otwarta.
- **Twoja pozycja** jest rysowana dopiero po naciśnięciu przycisku i zezwoleniu w przeglądarce. Zostaje w twojej przeglądarce i nigdy nie jest wysyłana na serwer. (Wymaga https.)
- **Wyszukiwanie:** wpisz miejsce albo adres i naciśnij szukaj. Długie przytrzymanie mapy stawia punkt.
- **Rozpocznij trasę** wysyła cel do twojego samochodu (jeśli wtyczka samochodu oferuje nawigację) albo otwiera twoją aplikację nawigacyjną.
- **Domyślnie nic nie jest ładowane.** Mapa pokazuje OpenStreetMap przez tę aplikację dopiero po włączeniu *Pokaż informacje z mapy* w usługach online ustawień systemu.

Więcej szczegółów: [Mapa](integrations.pl.md#mapa).

### Koszty

**Koszty** pokazują, na co idą twoje pieniądze. Mają dwie karty: przegląd i *Koszty stałe*.

**Przegląd**

- Na górze: suma przedziału, średnia na dzień, tydzień lub miesiąc, *Wszystkie koszty na 100 km* i najdroższy wpis.
- *Na co idą pieniądze* to jeden pasek i lista według rodzaju (na przykład paliwo albo prąd, serwis, modyfikacje, części, koszty stałe). Stuknij rodzaj, żeby wymienić jego wpisy pod nim.
    - Pieniądze drugiej energii (prąd w hybrydzie plug-in) to osobny rodzaj, w osobnym kolorze. Każde tankowanie pokazuje się w jednostce swojej energii.
- Potem wykres na okres i lista każdego wpisu z ceną. Stuknij kategorię, żeby ją przefiltrować.
- Pod nimi: zużycie, cena za litr i kilometry.

**Przedział.** Wybierz go obok kart: *Dni*, *Tygodnie* albo *Miesiące* – i ile.

- Dni: od 1, 3 lub 7 do 90. Tygodnie: od 1 do 52. Miesiące: od 1 do 60.
- Gdy przełączasz między nimi, zostaje mniej więcej ten sam przedział.
- Strona otwiera się na najkrótszym z 3, 6 i 12 miesięcy, który obejmuje wszystkie twoje wpisy.

### Koszty stałe

**Koszty stałe** to pieniądze, które płacisz raz po raz (podatek od pojazdu, ubezpieczenie, **leasing**, rata **finansowania**, **wynajem** albo abonament na samochód, plan serwisowy lub gwarancja, parking, członkostwo, aplikacje i karty do ładowania – albo, jednorazowo, winieta) i dokument, który to potwierdza – jedna karta. Na górze *Sfotografuj* albo *Prześlij* dokument; to, czego jeszcze nie zaksięgowałeś, czeka zaraz pod nim; koszty stałe są potem.

1. Dodaj wpis – albo pozwól, żeby wypełnił go dokument (polisa, faktura albo paragon: przycisk *Prześlij dokument* w prawym górnym rogu otwiera okno, w którym go *Skanujesz* albo *Przesyłasz* plik, patrz [Faktury](#faktury); jest odczytywany na tym serwerze i wypełnia formularz do sprawdzenia – **nic nie jest księgowane samo**): **rodzaj**, **kwota za płatność**, **jak często** jest płacona (rocznie, półrocznie, kwartalnie, miesięcznie albo jednorazowo), **pierwszy termin płatności** (pierwsza płatność, potem co miesiąc, kwartał, pół roku lub rok) i, jeśli chcesz, **koniec**.
2. Każda płatność jest liczona w dniu, w którym przypada, nigdy z góry. Dzień, którego nie ma w miesiącu (31.), przypada na ostatni dzień miesiąca.
3. Gdy kwota się zmienia (nowa rata ubezpieczenia), zacznij nowy wpis i nadaj staremu datę końca.
4. **Samochód w leasingu, na finansowaniu albo wynajmowany:** wpisz miesięczną ratę jako koszt stały rodzaju *Leasing*, *Finansowanie* albo *Wynajem / abonament na samochód* (z końcem umowy jako **końcem**). Płatność specjalna, rata końcowa albo wynajem pojedynczej podróży to wpis tego samego rodzaju płacony **jednorazowo**.

**Leasing, finansowanie i wynajem** mają własny blok, *Szczegóły umowy* – to, czego potrzebuje koniec umowy i porównanie: **dostawca** (firma leasingowa, bank, wypożyczalnia) i **numer umowy**, **liczba kilometrów w roku wliczona w cenę** i **cena za dodatkowy kilometr**, **wpłata własna** (płatność specjalna), **rata końcowa** albo **wartość rezydualna** oraz dzień, w którym **umowa kończy się**. Blok pokazuje się tylko wtedy, gdy rodzaj jest jednym z tych trzech; każdy inny rodzaj nic z tego nie zachowuje. Wszystko jest opcjonalne. Płatność specjalna, rata końcowa albo wynajem pojedynczej podróży mogą też być wpisem tego samego rodzaju płaconym **jednorazowo**.

Każda karta pokazuje datę, nazwę, rodzaj i kwotę; wszystko inne jest za **Szczegółami**.

**Ubezpieczenie** ma więcej pól – to, czego potrzebujesz, żeby je porównać albo zmienić ubezpieczyciela: **ubezpieczyciel** i **numer polisy**, **zakres ochrony** (tylko OC, z AC częściowym, z pełnym AC) i jego **udział własny**, **klasa zniżek**, **przebieg roczny**, na którym oparta jest składka, **taryfa**, **gdzie samochód stoi w nocy**, **użytkowanie**, **wiązanie z warsztatem** i **ochrona zniżek**, dzień, w którym **obecny okres kończy się**, i **wypowiedzenie** (miesięcy przed końcem). Karta mówi *Wypowiedz do* – ostatni dzień na złożenie wypowiedzenia. Pola pokazują się tylko wtedy, gdy rodzaj to *Ubezpieczenie*; każdy inny rodzaj nic z nich nie zachowuje. Wszystkie są opcjonalne.

### Faktury

**Faktury** są dla dokumentu, z którego powstają koszty. Zaczynają się od przycisku *Prześlij dokument* w prawym górnym rogu karty *Koszty stałe*. Dokument, który nie jest jeszcze zaksięgowany, czeka na górze tej karty. **Car Assistant tylko czyta dokument – nie przechowuje go:** gdy zapiszesz wpis, dokument znika. Kto chce go zachować, sam wkłada go do *Dokumentów* (strona *Pliki*). Wszystko jest odczytywane **na twoim własnym serwerze**. Nic nie jest nigdzie wysyłane.

1. Naciśnij *Prześlij dokument* w prawym górnym rogu. Okno wyjaśnia to kilkoma słowami i oferuje dwa sposoby: *Skanuj* dokument aparatem albo *Prześlij* PDF, obraz lub skan. Faktury po niemiecku, angielsku i polsku działają.
2. Car Assistant czyta tekst (tekst z PDF albo rozpoznawanie tekstu dla zdjęcia). Potem prowadzi cię przez **trzy kroki** – kropki pod nagłówkiem pokazują, gdzie jesteś:
   1. **Krok 1 z 3 – Co odczytano?** Wszystko, co znalazł, do obejrzenia – nie ma tu nic do wpisywania: nadawca, numer faktury, data, razem (mały znaczek mówi, że netto + VAT = razem), netto i VAT, przebieg oraz to, co ma tylko polisa, umowa albo paragon paliwowy. Razem, które dało się tylko zgadnąć, jest odnotowane. Potem *Dalej*.
   2. **Krok 2 z 3 – W jakiej kategorii zapisać?** Jeden z kosztów jednorazowych (serwis, części, modyfikacja, tankowanie) albo jeden rodzaj kosztów stałych (podatek, ubezpieczenie, leasing, finansowanie, wynajem ... jest też *Inne*). Ta, na którą wskazują słowa na dokumencie, jest oznaczona *Sugestia* i już wybrana – możesz wybrać inną. Funkcja, którą wyłączyłeś, nie jest oferowana. Potem *Dalej*.
   3. **Krok 3 z 3** – zwykły formularz tej kategorii ze wszystkimi polami – także pustymi, jak przy edycji wpisu – wypełniony z dokumentu (to, co odczytano, jest w ramce). Leasing ma inne pola niż podatek od pojazdu: formularz ma to, co ma jego kategoria, nic więcej. Sprawdź i zmień tu to, co jest błędne, potem naciśnij *Zapisz*.
3. Na każdym kroku **Anuluj** stoi po lewej (najpierw pyta, potem wyrzuca dokument), a **Dalej** – na ostatnim kroku **Zapisz** – po prawej. **Nic nie jest zapisywane przed ostatnim krokiem**, a strzałka w lewym górnym rogu strony cofa o jeden krok; to, co wybrałeś, zostaje.

- Razem, które tylko zgadnięto (największa liczba na stronie), jest odnotowane w kroku 1 i obramowane na żółto w formularzu kroku 3.
- Dokument jest odczytywany i potem znika: gdy zapiszesz wpis, jest usuwany razem ze swoim plikiem. Ten sam plik przesłany dwa razy jest zauważany, gdy czeka.
- Wycena, list przewozowy albo wezwanie do zapłaty są rozpoznawane i oznaczane.
- **Polisa ubezpieczeniowa** (albo pismo zmieniające umowę) jest czytana w całości, do 14 stron: składka JEDNEJ płatności i jak często jest płacona, okres, numer polisy, zakres ochrony i udział własny, klasa zniżek, przebieg roczny, gdzie stoi samochód, użytkowanie, wypowiedzenie i dzień, do którego trzeba wypowiedzieć. Krok 1 pokazuje to wszystko, wartości polisy w osobnym pasie; **krok 3** to koszt stały *Ubezpieczenie* z tym wszystkim wypełnionym, więc możesz porównać go z dokumentem i zmienić. To, co nie jest pewne, zostaje puste. Umowa leasingu, finansowania albo wynajmu jest czytana tak samo.
- Zdjęcia i skany wymagają rozpoznawania tekstu na serwerze (dodatek je ma). Plik, którego nie da się odczytać, także czeka. Nadal możesz przejść przez kroki i wpisać wartości – albo anulować.

### Warsztat

**Warsztat** trzyma to, co nadchodzi dla twojego samochodu, i wszystko, co z nim zrobiono. Ma cztery karty, a każda ma przycisk plus dla nowego wpisu. Wpis otwiera się na pierwszej karcie, *Konserwacji*.

- **Konserwacja** to plan twojego samochodu: zadania, które wracają raz po raz, na przykład *wymień pióra wycieraczek*.
    - Dla każdego zadania ustawiasz, jak często ma przypadać: co tyle a tyle kilometrów, co tyle a tyle miesięcy albo jedno i drugie. Wpisujesz też, kiedy zostało ostatnio wykonane (data i przebieg).
    - Karta otwiera się zadaniami, które cię potrzebują: pierścień (zaległe, wkrótce, w porządku) i nagłówek, taki jak *1 zaległe*. Stuknięcie zadania je otwiera.
    - Każde zadanie to karta: interwał, pasek postępu i *ostatnio* / *termin*. Karty stoją w kolejności pierścienia na górze: najpierw to, co zaległe, potem to, co wkrótce, potem reszta – w każdej grupie zadanie, które jest pierwsze. Zadania z wyłączonymi przypomnieniami stoją na końcu.
    - *Edytuj* (w prawym dolnym rogu karty) otwiera okno: *Wykonano teraz – przy przebiegu* z przyciskiem *Wykonano* na górze i formularzem zadania pod nim.
    - *Wykonano* bierze dzisiejszą datę i przebieg z okna jako ostatni raz i zawsze zapisuje też dla niego linię w *Książce serwisowej* – bez kosztu i warsztatu; możesz je dodać do linii później. Jeśli książka serwisowa ma już wpis z dzisiaj dla tego zadania (nazywa słowo kluczowe zadania albo nosi jego tytuł), ten wpis jest linią i druga nie jest zapisywana.
    - Zadanie dostaje symbol, który pasuje do jego tytułu (zadanie hamulcowe dostaje symbol hamulca). Żeby wybrać go samemu, stuknij symbol przed tytułem: otwiera się siatka z ponad stu symbolami. *Automatycznie* pozwala tytułowi zdecydować od nowa.
    - Przełącznik na dole formularza, *Włącz przypomnienia*, mówi, czy przypominamy ci o tym zadaniu.
    - Nie ma gotowych zadań, bo każdy samochód jest inny.
    - Dni i kilometry to jedna kolejność: zadanie w kilometrach liczy się w tempie twojego samochodu (kilometry, które przejechał w ostatnich sześciu miesiącach), więc zadanie, które jest pierwsze, jest na górze – na tej karcie i na kafelku *Warsztat* pulpitu.
- **Książka serwisowa** to historia tego, co zrobiono: data, przebieg, praca, warsztat i koszt.
- **Części** trzymają to, co kupiłeś: nazwę, numer części, sklep, ilość, koszt – i to, czy jest zamontowane. Karty wyglądają jak paragony: data i sklep, pozycja i cena, szczegóły.
- **Modyfikacje** trzymają to, co zmieniłeś w samochodzie: data, przebieg, praca i koszt. Karty są pogrupowane według roku, z sumą roku.

Notatki wpisu są wypisane pod jego faktami.

Jak używać Warsztatu dzień po dniu, żeby w zapisie nie brakowało żadnego serwisu: [Warsztat na co dzień](#warsztat-na-co-dzień).

### Terminy

**Terminy** to daty, które nadchodzą: następne badanie techniczne, serwis, ubezpieczenie, podatek albo cokolwiek innego.

- Na pulpicie kafelek *Terminy* pokazuje najwyżej trzy: najpierw to, co nadchodzi, potem to, co niedawno minęło, na końcu to, co jest spóźnione od dawna. Data jest pokazywana tylko tu – także badanie techniczne: nigdy w *Bezpieczeństwie* i nigdy jako zadanie *Warsztatu*.
- Na górze stoi **kalendarz**. Pokazuje jeden miesiąc jako siatkę dni (poniedziałek pierwszy). Dzisiaj jest otoczone kółkiem.
    - Na telefonie terminy to kolorowe kropki. Na szerokim ekranie pokazują swoje nazwy. Kolor mówi, jak pilne są.
    - Stuknięcie dnia pokazuje jego terminy. *Dodaj termin* zaczyna nowy w tym dniu.
- Pod nim jedna zwarta lista pokazuje terminy. Każdy ma przycisk *Edytuj*. Grupy *Nadchodzące* i *Zakończone terminy* (oznaczone jako wykonane) pokazują się tylko wtedy, gdy taki termin jest.
- Termin ma **rodzaj**, **tytuł** i **miesiąc albo dzień**. Data jest zapisana tak, jak ustawiłeś w ustawieniach regionu.
- **Powtarzanie:** pod datą *Powtarzaj* sprawia, że termin wraca – *Co … dni / tygodni / miesięcy / lat*: wybierz jednostkę, potem liczbę (*co 2 lata* dla badania technicznego, *co 2 miesiące* dla kontroli), opcjonalnie *Do* jakiegoś dnia. Pozostaje przypomnieniem, a nie kalendarzem pełnym dat: tylko NASTĘPNA data jest osobnym terminem, więc kafelek, przypomnienia i lista działają jak dotąd. Przycisk z ptaszkiem w wierszu (*Oznacz jako wykonane*), przełącznik *Wykonano* w formularzu albo termin zapisany jako wykonany trzymają go w *Zakończonych terminach* i tworzą następny z tym samym tytułem, rodzajem, notatkami i regułą. Na liście reguła stoi pod tytułem (*Co 2 tygodnie*).
    - **Rytm zostaje.** Cotygodniowy termin w sobotę jest znowu w sobotę, nawet gdy odhaczyłeś go w poniedziałek. Seria, która jest w zaległości, nie piętrzy się: następna data to pierwsza po dzisiejszej. Przełącznik *Licz od dnia wykonania* liczy zamiast tego od dnia, w którym go odhaczyłeś (*trzy miesiące po serwisie*).
    - **Miesiące i lata** zachowują dzień, w którym seria się zaczęła: termin 31. jest 28 lutego i znowu 31 marca. Termin, który nazywa tylko miesiąc, zostaje na końcu swojego miesiąca i powtarza się co miesiąc albo co rok, nie codziennie ani co tydzień.
    - Kalendarz rysuje daty, które następują po otwartej, jaśniej (kółko zamiast kropki, przerywana krawędź) – tylko narysowane, jeszcze niezrobione. Seria liczona od dnia wykonania ich nie ma, bo jej przyszłość zależy od dnia, w którym ją odhaczysz.
    - **Żeby przerwać:** *Do* kończy serię po tym dniu; *Powtarzaj → Nigdy* na otwartym terminie kończy ją od razu. Daty, które są wykonane, zostają na liście.
- **Przypomnienia:** aplikacja może ci przypomnieć, zanim termin nadejdzie. Włącz wiadomość w *Ustawienia → Użytkownik → Powiadomienia*. Następna data serii to osobny termin, a więc osobna wiadomość.
- **Twój własny kalendarz:** mały przycisk kalendarza wydaje plik dla twojego kalendarza. Patrz [Terminy w twoim kalendarzu](#terminy-w-twoim-kalendarzu).

### Opony

**Opony** trzymają jeden komplet na sezon: letni, zimowy i całoroczny. Każdy sezon ma własną kartę.

Komplet ma:

- nazwę
- rozmiary (przód i tył)
- miejsce przechowywania
- notatki
- zalecane ciśnienia: normalne i przy pełnym obciążeniu, dla osi przedniej i tylnej

Co możesz zrobić:

- Ołówek otwiera jeden formularz dla wszystkich trzech sezonów, z jednym *Zapisz*.
- *Opony zostały założone* (na komplecie, który nie jest założony): zapisuje to, co wpisałeś, i oznacza komplet jako ten, który jest na samochodzie. Data i przebieg są odnotowane, a jego karta jest w ramce. Komplet, który jest założony, nosi symbol tarczy.
- *Wyczyść* usuwa komplet, po zapytaniu – z jego ciśnieniami i oznaczeniem *założone*.
- Gdy twój samochód zgłasza ciśnienie w oponach, ostatnio zmierzona wartość jest pokazana obok zalecanych ciśnień.

### Instrukcja

**Instrukcja** trzyma instrukcję obsługi twojego samochodu w aplikacji. Możesz ją czytać strona po stronie – także bez połączenia z internetem.

1. Naciśnij *Importuj instrukcję* i wybierz plik. Może to być:
    - **PDF** (z warstwą tekstową, nie skan – inaczej wyszukiwanie niczego nie znajdzie)
    - **EPUB**
    - plik tekstowy albo **Markdown**
    - [pakiet ze zdjęciami stron](manual-package.pl.md)
2. Aplikacja czyta plik **na twoim własnym serwerze**. Nic nie jest nigdzie wysyłane. Buduje listę rozdziałów.
3. Strona wymienia rozdziały. Stuknięcie otwiera stronę.

Podczas czytania:

- Pole wyszukiwania znajduje słowo w całej instrukcji i pokazuje je w jego zdaniu.
- *Czytaj dalej* prowadzi z powrotem do miejsca, w którym skończyłeś.
- Strony pokazują się jako obraz albo jako tekst.

Możesz też:

- *Eksportuj* zapisuje EPUB instrukcji.
- *Zastąp* importuje inny plik.
- Przycisk kosza usuwa całą instrukcję, z jej stronami, rozdziałami i pozycją czytania.

### Paliwo

**Paliwo** trzyma twoje tankowania, według miesięcy. Na górze ma wyszukiwanie stacji paliw.

**Wyszukiwanie stacji paliw**

- Wie, czego potrzebuje twój samochód (diesla czy benzyny), i szuka w promieniu 15 km.
- Każda stacja to jedna linia: nazwa, odległość i cena. Najtańsza jest zaznaczona na zielono.
- Dwa przyciski wybierają *w pobliżu samochodu* albo *moja pozycja*. Oba są szare, dopóki nie naciśniesz jednego. Wtedy wybrany świeci na zielono.
- Tam, gdzie kraj twojego Home Assistant ma źródło cen, które wymaga twojego własnego klucza (Niemcy: Tankerkönig), a ty jeszcze go nie zapisałeś, karta mówi o tym w żółtej notatce, dwóch przycisków nie widać, a pole na adres stoi tam szare. Zdobądź darmowy klucz (link na karcie) i wpisz go pod kołem zębatym – wtedy wyszukiwanie jest otwarte. Pod kołem zębatym możesz też wybrać jako źródło *OpenStreetMap* (bez cen) i szukać od razu.
- Tam, gdzie samochód nie zgłosił pozycji, a twoje urządzenie nie potrafi podać własnej (połączenie, które nie jest bezpieczne, ramka, która nie może pytać), oba przyciski znikają, a samo stoi pole na **adres**: wpisz go i naciśnij Enter albo lupę. Tekst trafia do usługi wyszukiwania mapy (OpenStreetMap albo tej ustawionej w *Systemie*) – tylko gdy to naciśniesz, tylko gdy *Pokaż informacje z mapy* jest włączone (inaczej karta o tym mówi i nic nie jest wysyłane) i nic więcej o tobie.
- *Rozpocznij trasę* przy stacji otwiera twoją aplikację nawigacyjną.
- Koło zębate na górze zawiera ustawienia cen paliw: źródła cen według kraju, twoje własne klucze, wartości startowe.

**Zeskanuj paragon**

- Na górze formularza tankowania – nowego albo któregokolwiek istniejącego (stuknij jego kartę) – *Skanuj* robi zdjęcie paragonu paliwowego (telefon otwiera aparat). *Wczytaj plik* bierze zdjęcie z biblioteki albo PDF.
- Plik jest odczytywany **na twoim własnym serwerze** (rozpoznawanie tekstu przez Tesseract, nic nie trafia do internetu) i od razu wyrzucany. Wypełnia tylko formularz: datę, ilość, cenę za jednostkę, razem, nazwę stacji, produkt (na przykład *Super E10*) i przebieg – gdy stacja go wydrukowała, a wpis jeszcze go nie ma. Przebieg, który już jest, zostaje.
- Wypełnione pola są zaznaczone. Sprawdź je i zapisz.
- Aplikacja sprawdza, czy *ilość × cena = razem*. To znajduje błędnie odczytaną cyfrę i wylicza jedną brakującą wartość – i mówi ci, kiedy to zrobiła.
- Bez rozpoznawania tekstu na serwerze przycisku nie ma.
- Więcej w [Szybkim wpisie](#szybki-wpis-przebieg-i-tankowania).

**Samochód elektryczny**

- Ta sama strona szuka stacji ładowania (*Wyszukiwanie stacji ładowania*): w pobliżu samochodu albo w pobliżu ciebie.
- Pokazuje wtyczki i ich moc. Możesz sortować według odległości albo mocy i filtrować przez *co najmniej 22 / 50 / 150 kW* oraz wtyczkę (CCS, Type 2, CHAdeMO, NACS). Stuknięcie otwiera wybraną przez ciebie nawigację.
- Wyszukiwanie czeka na swoje źródło, tak jak wyszukiwanie paliwa: dopóki darmowy klucz Open Charge Map nie jest zapisany pod kołem zębatym (jest wtedy używany jako pierwszy) albo nie wybierzesz tam OpenStreetMap (bez klucza), karta mówi o tym w żółtej notatce, a jej przycisków nie da się nacisnąć. Nie wiadomo, czy punkt jest teraz wolny. Patrz [Dostawcy punktów ładowania](charge-providers.pl.md).
- Koło zębate zawiera też *Prąd w domu*: twoją cenę za kWh. Dzięki niej wolne ładowanie bez rachunku jest liczone jako oszacowanie (oznaczone ~).

**Karta wallboxa.** Na stronie ładowania samochodu elektrycznego karta pokazuje ładowanie w trakcie – gdy tylko coś powie Car Assistant, co robi wallbox (wtyczka albo [wtyczka Home Assistant](home-assistant.pl.md#wallbox)).

- **Pierścień** z baterią i celem jako znacznikiem. Kropki biegną wokół niego, gdy płynie moc.
- **Moc w kW**, na tle tego, co wallbox może dać przy ustawionym limicie. Wolty i ampery. **Krzywa mocy**.
- Liczby ładowania: energia, jak długo, koszt według twojej ceny w domu, kiedy się skończy, udział, który nie dotarł do baterii.
- Stan na każdą chwilę: *Brak auta, Podłączone, Oczekuje, Ładuje, Zakończone, Usterka*.
- Ładowanie w wallboxie, który liczy swoją energię, jest **księgowane z dokładną liczbą kWh** (i kosztem według ceny w domu), gdy się kończy. Nie ma nic do wpisywania.
- Nic nie jest rysowane, jeśli nie jest znane. Rozwijana sekcja *Skąd pochodzą wartości* nazywa to, co za tym stoi.
- **Przyciski** na to, co osoba chce zrobić przy wallboxie: wstrzymać albo wznowić, ładować teraz, potwierdzić usterkę, zmienić limit prądu o jeden krok i wybrać tryb. Są tylko dla administratorów i tylko dla tego, co wallbox tego samochodu potrafi ([jak to działa](home-assistant.pl.md#sterowanie-wallboxem)).

**Samochód z dwoma rodzajami energii** (dwupaliwowy, hybryda plug-in, z przedłużaczem zasięgu)

- Strona ma **jedną kartę na każdą energię**. Karta ma symbol i słowo: *Paliwo* i *Ładowanie* dla hybrydy plug-in albo samochodu z przedłużaczem zasięgu (strona nazywa się wtedy *Paliwo i ładowanie*), nazwy dwóch paliw dla samochodu dwupaliwowego. Samochód z jedną energią nie ma kart.
- Wszystko na stronie należy do otwartej karty:
    - lista jej wpisów
    - karta z własnymi liczbami: liczba, średnie zużycie i koszt na 100 km tej energii, z jej własnych tankowań. Są dokładne, gdy samochód jechał na tej energii między dwoma pełnymi zbiornikami. Liczą się też kilometry na drugiej energii – więc dla hybrydy plug-in jest to udział tej energii w 100 km jazdy.
    - formularz, ze słowami i jednostką tej energii (litry albo kilowatogodziny; serwer w jednostkach amerykańskich pokazuje galony tylko zamiast litrów)
    - wyszukiwanie: stacje paliw na karcie z benzyną albo dieslem, punkty ładowania (z wtyczkami samochodu) na karcie ładowania. Żadne otwarte źródło nie zna stacji gazu, więc jej karta nie ma wyszukiwania.
    - tankowanie albo ładowanie, które samochód zauważył sam, każde na karcie swojej energii
- Paragon, który nazywa gaz, jest rozpoznawany.
- Hybryda plug-in: karta wallboxa, sesje ładowania i ich liczby są na jej karcie ładowania.
- Eksport CSV i PDF tankowań dostaje kolumnę *Paliwo* po ilości (gaz w swojej własnej jednostce).

### Przebieg

**Przebieg** to liczba kilometrów, które przejechał twój samochód. Car Assistant używa go do zużycia, terminów i przejazdów – więc musi być prawidłowy.

**Wpisz odczyt**

1. Stuknij przebieg. To ciemne pole licznika, które obraca się we wpis. Wpis pokazuje ostatni odczyt jako podpowiedź.
2. Wpisz liczbę. Albo zrób zdjęcie zestawu wskaźników (przycisk aparatu) lub wybierz je (przycisk przesyłania).
3. Naciśnij ptaszek, żeby zapisać. Stuknięcie gdziekolwiek indziej obraca pole z powrotem. Przed ptaszkiem nic nie jest zapisywane.

- Zdjęcie jest odczytywane na twoim własnym serwerze, tak jak paragon, i nigdy nie jest przechowywane.
- Liczba, którą znajdzie, jest tylko propozycją. Jest porównywana z ostatnim odczytem. Pojawia się ostrzeżenie, gdy jest niższa albo znacznie wyższa.
- Samochód bez żadnego odczytu dostaje ten sam wpis dla pierwszego.
- Tablica stoi pod samochodem – także pod zasięgiem. To miejsce do zmiany przebiegu.
- Dane pojazdu mają ten sam wpis, jako pole na górze karty *Odczyty licznika*.

**Odczyt, który nie pasuje**

- Liczba poniżej ostatniego odczytu albo znacznie powyżej (więcej niż 100 000 km) nie jest zapisywana, zanim jej nie potwierdzisz. Strona mówi dlaczego i oferuje *Zapisz mimo to*.
- Błędny odczyt zaburza zużycie, terminy i przejazdy – także te wpisane przed nim. Dlatego gdy coś nie pasuje, aplikacja o tym mówi.

**Gdy samochód zgłasza przebieg sam**

- Jeśli wtyczka zgłasza przebieg, nie ma nic do wpisywania. Pole licznika nie jest pokazywane. Zamiast niego widżet przebiegu pokazuje liczbę (jest domyślnie włączony dla takiego samochodu).
- To trwa tylko tak długo, jak istnieje wtyczka. Usuń ją (albo wyczyść czujnik Home Assistant samochodu), a przebieg znowu jest twój. Ostatni odczyt zostaje i pole licznika wraca.
- Wpis w danych pojazdu jest tylko wtedy, gdy żadna wtyczka nie zgłasza przebiegu.

**Lista wszystkich odczytów**

- Otwórz ją linkiem *Wszystkie odczyty* na odwrocie pola licznika.
- Wymienia każdą wartość przebiegu samochodu: odczyty, tankowania, wpisy serwisowe, modyfikacje i przejazdy – **miesiąc po miesiącu**.
- U góry: mały wykres całej historii. Pod nim najpierw odczyty, które nie pasują do pozostałych (na przykład 52 000, 520 000, 52 500 zaznacza 520 000).
- Potem jedna linia na miesiąc z tym, co w nim przejechano. Stuknięcie otwiera jego odczyty. Miesiące ładują się po sześć naraz.
- Odczyt, który wpisałeś, można tam usunąć – **tak samo jak ten, który zgłosiła wtyczka**. Mówi *Wtyczka: <nazwa>*, więc błędną wartość zawsze można poprawić. Przy pozostałych ołówek otwiera wpis.

**Widżet Przebieg**

- Tylko **pokazuje** liczbę. Nie ma własnego wpisu.
- Na początku jest wyłączony. W jego ustawieniach wybierz jeden z trzech wyglądów:
    - *Tekst* – zwykła liczba (standard)
    - *Bębenki*
    - *Pole licznika* – to samo pole bez obracania. Podąża za szerokością swojego miejsca. Tablica stoi wtedy w widżecie i nie jest pokazywana drugi raz pod samochodem.
- W wyglądach *Tekst* i *Bębenki* kafelek pokazuje też kilometry z ostatnich sześciu miesięcy jako małe słupki (ten miesiąc zaznaczony). Nic więcej, żeby kafelek był spokojny.

### Samochody z dwoma rodzajami energii

Niektóre samochody używają dwóch rodzajów energii: benzyny i gazu (dwupaliwowe), hybrydy plug-in albo przedłużacza zasięgu. Car Assistant trzyma każdą energię osobno.

**Wybierz energie**

1. Gdy dodajesz samochód, wybierz **pierwszą energię**. Nic nie jest wybrane z góry, a samochód jest tworzony dopiero wtedy, gdy oba pytania mają odpowiedź. (Energia jest potem ustalona: patrz następna sekcja.)
2. Wybierz **drugą energię** – albo *Brak*, jeśli samochód ma tylko jedną. Drugi wiersz oferuje tylko to, co pasuje do pierwszego, i czeka, aż pierwszy zostanie wybrany. Gdy wybierzesz inną pierwszą energię, wybór drugiej jest czyszczony i wybierasz go jeszcze raz.

Możliwe są takie pary:

- benzyna albo diesel plus **gaz** (LPG, CNG) – samochód dwupaliwowy
- benzyna albo diesel plus **prąd** – hybryda plug-in
- gaz plus **benzyna** – zbiornik benzyny samochodu, który jeździ na gazie
- samochód elektryczny plus **benzyna** – przedłużacz zasięgu

*Hybryda* to samochód benzynowy albo diesel. Wybierz to i prąd jako drugą energię, jeśli samochód ma wtyczkę. (Samochód, który wcześniej został wpisany jako *Hybryda*, zachowuje ten wybór.)

Wprowadzenie i nowy samochód zadają te same dwa pytania i tylko podstawy (nazwa, tablica, przebieg). Wszystko inne – zbiornik, bateria, wtyczki, identyfikacja, dokumenty, zdjęcie – dodajesz w danych pojazdu. Hybryda plug-in pyta tam o baterię i wtyczkę AC.

**Poziomy ostrzegawcze.** Druga energia ma **własne poziomy** (*Druga energia: żółty / czerwony przy lub poniżej*).

- Żółty przy 20 %, chyba że ustawisz inny poziom.
- Czerwony tylko tam, gdzie ustawisz poziom. Bateria hybrydy plug-in jest pusta celowo.

**Warto wiedzieć**

- Ładowanie hybrydy plug-in to wpis drugiej energii (kWh, cena za kWh). Jest zauważane z poziomu baterii i sygnału ładowania, tak jak ładowanie samochodu elektrycznego.
- Tankowania drugiej energii nie ruszają zużycia pierwszego paliwa.

### Energia samochodu jest ustalona

Gdy dodajesz samochód, wybierasz jego **energię** – benzynę, diesla, gaz, gaz ziemny albo prąd – i **drugą energię** (albo *Brak*). Nic nie jest wybrane z góry: samochód jest tworzony dopiero wtedy, gdy wybierzesz oba.

**Potem energii nie można zmienić.** Dane pojazdu nadal ją pokazują – jako złożoną kartę *Energia samochodu* (jak *Identyfikacja*; otwórz ją, żeby zobaczyć): małą, w dwóch kolumnach (*Pierwszy rodzaj energii*, *Drugi rodzaj energii*) z jednym kafelkiem w każdej, lekko przezroczystym i z kłódką – a kafelek już nie reaguje. Naciśnij **(?)** obok niego, żeby wrócić do tej strony.

**Dlaczego?** Prawie wszystko, co aplikacja liczy i oferuje, wynika z energii:

- jednostki (litry, kilogramy, kWh), zużycie i koszty na 100 km,
- strona paliwa i jej karty (*Paliwo* albo *Ładowanie*), ceny i poziomy, które cię ostrzegają,
- pola, które oferuje strona: zbiornik albo bateria, wtyczki, poziom AdBlue tylko dla diesla, ładowanie tylko dla samochodu z wtyczką.

Gdyby energię można było zmienić potem, stare wpisy byłyby liczone w złej jednostce, a wiele wyborów nie dałoby się już czysto zaoferować. Dlatego decyduje się raz, na początku.

**Samochód sprzed zmiany.** Samochód, który został dodany starszą wersją i nadal ma standardową *Benzynę* bez drugiej energii, mógł nigdy nie być wybrany celowo. Dla takiego samochodu dane pojazdu proszą teraz o energię: samochód pokazuje notatkę, wybór jest wymagany, a po zapisaniu zostaje ustalony. Do tego czasu wszystko jest pokazywane jak dotąd i nic nie jest ukryte. Samochód, który ma już inną energię albo drugą, zachowuje ją taką, jaka jest – liczy się jako wybrany.

**Wybrano źle?** Dodaj samochód jeszcze raz z właściwą energią. Tankowania możesz przenieść eksportem i importem CSV na stronie *Paliwo*.

### Plan dodatków

**Plan dodatków** to plan dodatków do paliwa, który robisz sam. Mówi ci, które tankowanie dostaje który dodatek – a potem pyta: *Czy został dodany?* Nic nie jest sprzedawane ani polecane. Jest wyłączony, dopóki go nie włączysz.

**Strona**

- **Pierścień** u góry pokazuje rundę. Przystanki biegną zgodnie z ruchem wskazówek zegara od góry. Następny przystanek jest duży, te za nim są odhaczone, linia podąża za tym, co zrobione.
    - Obok pierścienia: to, czego potrzebuje następne tankowanie (*Przed tankowaniem*) – albo, zaraz po tankowaniu z dodatkiem, pytanie (*Po tankowaniu*).
- Pod pierścieniem są trzy okna. Każde ma własne *Edytuj* i własne *Zapisz*. Zapisanie jednego okna zostawia pozostałe takimi, jakie były.
    1. **Dodatki** – do czterech, po jednej linii: nazwa i ilość (ml albo l).
    2. **Punkty tankowania** – przystanki rundy, jako kafelki na całą szerokość. Gdy jest ich więcej, niż się mieści, rząd się przewija. Każdy kafelek to jedno tankowanie: zwykłe albo z jednym z twoich dodatków. Po ostatnim kafelku plan zaczyna się od nowa. Następny przystanek jest zaznaczony.
    3. **Przypomnienie** – włączone albo wyłączone i zasięg, poniżej którego plan mówi, czego potrzebuje następne tankowanie: dodatku do przygotowania albo niczego.
- **(i)** w prawym górnym rogu otwiera *Jak to działa* w krótkim oknie.

**Zmień przystanki**

- Stuknięcie innego kafelka czyni go następnym tankowaniem. Strona najpierw pyta.
- *Edytuj* zamienia kafelki w wiersze. **Numer** przystanku jest jego uchwytem: przeciągnij go, żeby przesunąć przystanek. Klawisze strzałek przesuwają go o jedno miejsce. Pozycja, która jest następna, zostaje przy swoim numerze.

**Pytanie po tankowaniu**

- Po tankowaniu, przy którym planowano dodatek, aplikacja pyta *Czy został dodany?*
- *Tak* przesuwa plan dalej. *Nie* zostawia go na tym przystanku, a pytanie wraca przy następnym tankowaniu.
- Historia wymienia każde tankowanie z datą, przebiegiem i *dodano / nie dodano* (z godziną odpowiedzi).

**Widżet i wiadomość**

- Widżet pokazuje się tylko wtedy, gdy ma coś do powiedzenia: pytanie *Czy został dodany?*, dodatek do przygotowania (zasięg jest poniżej limitu) albo – niski zasięg, nic niezaplanowane – *nic do dodania*. Poza tym czeka poza widokiem. Gdy układasz stronę główną, jest tam jako miejsce zaznaczone linią przerywaną, żeby można było go przesunąć.
- **Wiadomość** na telefon włącza się w *Ustawienia → Użytkownik → Powiadomienia* (przełącznik *Plan tankowania*). Ma własny zasięg, jak niski zbiornik: puste oznacza zasięg planu, *0* oznacza, że gdy tylko dodatek jest następny.

**Warto wiedzieć.** Plan liczy tylko tankowania pierwszego paliwa. Tankowanie gazu ani go nie przesuwa, ani nie zadaje pytania.

![Plan dodatków: pytanie, przystanki jako kafelki, historia](screenshots/en/additive-plan.png)

### Kodowanie (sterowniki)

**Kodowanie** pokazuje sterowniki twojego samochodu. Jest jedna karta na sterownik, z jego adresem, nazwą, numerami części i jego kodowaniem jako bajtami.

- **Kodowanie fabryczne i bieżące.** Kodowanie *fabryczne* (*Werk*) jest zapisane raz i nigdy się nie zmienia. Bieżące jest z nim porównywane bajt po bajcie. Zmieniony bajt pokazuje, czym był.
- **Zmień bajt.** Otwórz sterownik: jego pierwszy bajt jest już wybrany. Stuknij inny bajt, a otworzy się jako osiem bitów (fabryczne i nowe), z notatką dla każdego bitu.
- **Grupuj bity.** Bity, które do siebie należą, można zgrupować. Wybierz je pod tabelą i naciśnij *Zgrupuj wybrane bity*. Wiersze grupy łączą się w jeden blok z JEDNĄ notatką (jej nazwą) pośrodku. Bajt może zawierać kilka grup. Grupę można też ustawić jako jedną liczbę albo rozwiązać.
- **Zapisz i resetuj.** Nic nie jest zapisywane, dopóki nie naciśniesz *Zapisz* przy sterowniku. *Resetuj* cofa wszystko, co tam zmieniłeś. *Nowe = fabryczne* wpisuje wartość fabryczną do bieżącego kodowania (jest zapisywane dopiero po naciśnięciu *Zapisz*).
- **Znajdź sterownik.** Wyszukiwanie znajduje sterownik po adresie albo nazwie. *Tylko zmienione* pokazuje sterowniki, których kodowanie się różni.
- Strona działa na każdym ekranie: bajty tworzą jedną równą siatkę, a edytor mieści się na małym telefonie.

### Dzienniki

**Dziennik** to pamiętnik wtyczki: co zrobiła i jakie wykonała wywołania.

- Każda wtyczka go ma – i każda integracja, która uruchamia własny kod (ta z `service`). Integracja, która jest tylko stronami i ustawieniami, go nie ma.
- Przycisk *Dzienniki* na jej kafelku pokazuje dziennik.
- Dla większej ilości szczegółów włącz ustawienie szczegółów (karta *Ogólne* jej ustawień). Wyłącza się samo po 1, 3 albo 7 dniach.
- Gdy usuniesz wtyczkę, jej dziennik odchodzi razem z nią.

## Warsztat na co dzień

Warsztat pomaga ci tylko wtedy, gdy jest **kompletny**. Ten rozdział pokazuje, co gdzie trafia, co robić po każdym rodzaju zadania i krótką rutynę, która nie pozwala przegapić żadnego serwisu. To, co pokazuje każda karta, opisano w [Warsztacie](#warsztat).

### Idea w jedną minutę

Są cztery karty i jedna zasada: **każdy fakt żyje w jednym miejscu.**

- **Konserwacja** odpowiada na pytanie *Co ma termin?* To twój plan: zadania, które wracają raz po raz. Patrzy w przód.
- **Książka serwisowa** odpowiada na pytanie *Co zrobiono?* Jedna linia na każdą wizytę albo zadanie: data, przebieg, praca, warsztat i koszt. Patrzy wstecz i jest twoim dowodem.
- **Części** odpowiadają na pytanie *Co kupiłem i czy jest zamontowane?*
- **Modyfikacje** odpowiadają na pytanie *Co zmieniłem w samochodzie?* Hak holowniczy, kamera samochodowa – rzeczy, które nie są ani zużyciem, ani konserwacją.

Karty współpracują. Zadanie z planu liczy się jako *wykonane*, gdy **mówi o tym książka serwisowa** (wpis nazywa jedno ze słów kluczowych zadania) albo gdy naciśniesz *Wykonano* na jego karcie – a *Wykonano* zapisuje swoją linię w książce serwisowej. Więc **książka serwisowa jest zapisem; plan jest jego widokiem.**

![Konserwacja: plan samochodu, zadania w kolejności pierścienia](screenshots/en/tasks.png)

### Ustaw plan raz

1. Weź **instrukcję obsługi albo książeczkę serwisową** swojego samochodu i wybierz zadania, które wracają: olej i filtr, płyn hamulcowy, filtr powietrza, filtr kabinowy, świece zapłonowe, płyn chłodzący, olej w skrzyni biegów, pasek, akumulator, pióra wycieraczek, opony ... Tylko to, co dotyczy *twojego* samochodu. ([Gdzie znajdę interwały dla mojego samochodu?](#gdzie-znajdę-interwały-dla-mojego-samochodu) mówi, gdzie szukać.)
2. Otwórz *Konserwację*, naciśnij przycisk plus i wypełnij jedno zadanie po drugim:
    - **Tytuł** – jak to nazywasz, na przykład *Płyn hamulcowy*.
    - **Interwał** w kilometrach, **Interwał (miesiące)** albo oba. Przy obu zadanie ma termin, gdy osiągnięty zostanie **pierwszy** z dwóch – jak *co 15 000 km albo 12 miesięcy, zależnie od tego, co nastąpi pierwsze*. Jeśli instrukcja podaje tylko jeden, wpisz tylko jeden.
    - **Ostatnio wykonano (data)** i **Ostatnio wykonano** (przebieg w tym dniu). Od nich zaczyna liczyć licznik: bez daty zadanie w miesiącach nie może liczyć, bez przebiegu zadanie w kilometrach nie może. Zadanie bez żadnego ostatniego razu nigdy nie ma terminu.
    - **Słowa kluczowe w książce serwisowej** – słowa, po których aplikacja wie, że *praca dla tego zadania jest w książce serwisowej*. Im dokładniejsze, tym lepiej: *płyn hamulcowy* znajduje prace przy płynie hamulcowym, a *hamulec* znalazłby też klocki hamulcowe. Kilka rozdziel przecinkami. Wielkie litery nie mają znaczenia. **Zadanie bez słów kluczowych nigdy nie czyta książki serwisowej** – można je ustawić tylko przez *Wykonano* albo edycję.
    - Zostaw **Włącz przypomnienia** włączone dla tego, o czym chcesz słyszeć ([Powiadomienia](#powiadomienia)).
3. Wpisz **przeszłość** do *Książki serwisowej*: wizyty, które jeszcze pamiętasz, każdą z prawdziwą datą i przebiegiem. Zadania znajdują je po słowach kluczowych, więc plan startuje od prawdy, a nie od domysłu.

### Co robić w każdym przypadku

**Zadanie wykonałeś sam** (pióra wycieraczek, żarówka, płyn do spryskiwaczy, ciśnienie w oponach):

1. W Warsztacie otwórz *Konserwację*, znajdź zadanie i naciśnij *Edytuj*.
2. U góry okna (*Wykonano teraz – przy przebiegu*) spójrz na przebieg (oferuje bieżący przebieg samochodu) i naciśnij *Wykonano*.

Zadanie zaczyna się od nowa od dziś, a *Książka serwisowa* dostaje swoją linię w tej samej chwili. To, czego linii brakuje, dodaj później przez *Edytuj*: koszt, notatkę, na przykład markę oleju. *Wykonano* zawsze znaczy **dziś**: dla pracy, którą zrobiłeś kilka dni temu, dodaj zamiast tego linię z prawdziwą datą do książki serwisowej (jak w następnym przypadku).

**Zadanie wykonał warsztat** (serwis, przegląd, naprawa):

1. **Tego samego dnia**, gdy faktura jest jeszcze w ręku, otwórz *Książkę serwisową* i naciśnij przycisk plus. (Używasz [Faktur](#faktury)? Prześlij tam fakturę: wypełnia ten formularz do sprawdzenia i jest tylko czytana, nie przechowywana.)
2. Wypełnij **Data**, **Przebieg**, **Wykonane prace**, **Warsztat**, **Koszt** (suma z faktury) i w **Notatkach** szczegóły: marki, numery części, co warsztat znalazł albo doradził.
3. Napisz **pracę słowami, które znają twoje zadania**: *Serwis oleju i filtra, filtr kabinowy, płyn hamulcowy*. Każde zadanie, którego słowo kluczowe stoi w tytule albo w notatkach, liczy się jako wykonane w tym dniu i przy tym przebiegu. Wizyta to **jeden wpis**, ile by zadań nie obejmowała.
4. Spójrz na *Konserwację*: zadania z wizyty zaczęły się od nowa. Jeśli któreś nie, jego słowa kluczowego nie ma w linii – wpisz to słowo do notatek linii albo słowo kluczowe do zadania.

![Książka serwisowa: jedna linia na każdą wizytę, z datą, przebiegiem, warsztatem i kosztem](screenshots/en/service.png)

**Kupiłeś części:**

1. Otwórz *Części* i naciśnij przycisk plus: **Data zakupu**, **Część**, **Numer części**, **Sklep / dostawca**, **Ilość**, **Koszt**.
2. Gdy część siedzi w samochodzie, włącz **Zamontowano** i wpisz **Zamontowano przy** (przebieg). Po latach wiesz, która część jest od kiedy i co zamówić ponownie.
3. **Licz każde euro raz.** Koszty z *Książki serwisowej*, *Części* i *Modyfikacji* są wszystkie sumowane w [Kosztach](#koszty). Więc: części, które kupiłeś i zamontowałeś sam, dostają swoją cenę w *Częściach*, a zadanie jest księgowane przez *Wykonano* (jego linia nie ma kosztu). Gdy część jest na fakturze warsztatu, **cała suma idzie do wpisu książki serwisowej**; możesz mimo to wymienić część w *Częściach* (dla numeru części) – ale bez ceny.

![Części: co kupiono, z ceną, ilością i miejscem montażu](screenshots/en/parts.png)

**Zmieniłeś samochód** (hak holowniczy, kamera samochodowa, inne koła):

Otwórz *Modyfikacje* i naciśnij przycisk plus: **Data**, **Przebieg**, **Wykonane prace**, **Koszt** i w **Notatkach** co to jest, gdzie to kupiłeś i kto to zamontował. Modyfikacja nie jest konserwacją, więc nie należy do książki serwisowej.

![Modyfikacje: co zmieniono w samochodzie, pogrupowane według roku](screenshots/en/mods.png)

**Nadchodzi stały termin** (ustawowe badanie techniczne, umówiona wizyta w warsztacie): to jest [termin](#terminy), a nie zadanie konserwacji. Trzymaj go tam. Warsztat jest od tego, co wraca, i od tego, co zrobiono.

### Zasady, które utrzymują kompletność

1. **Wpisz to tego samego dnia.** Przebieg, szczegóły i faktura są jeszcze pod ręką. Jutro już nie.
2. **Zawsze z przebiegiem.** Linia bez niego nie może ruszyć zadania w kilometrach, a historia ma dziurę. Przebieg wpisu liczy się też jako odczyt samochodu, więc wpisz liczbę starannie.
3. **Żadnej pracy bez wpisu** – także drobiazgów: ciśnienie w oponach, płyn do spryskiwaczy, żarówka. Zajmują dwadzieścia sekund i czynią książkę dowodem.
4. **Jedna wizyta, jeden wpis.** Nie dziel wizyty na kilka linii i nie wpisuj tej samej pracy dwa razy: gdy książka serwisowa ma już wpis z dzisiaj dla tego samego zadania, *Wykonano* nie zapisuje drugiej linii.
5. **Pisz pracę słowami ze słów kluczowych** (patrz wyżej).
6. **Zachowaj fakturę** – na papierze albo jako plik w *Dokumentach* – żeby każda linia miała swój dowód. (Skan z [Faktur](#faktury) tylko czyta dokument; nie przechowuje go.)
7. **Poprawiaj, nie usuwaj.** Edytuj błędną linię. Jeśli usuniesz linię, którą zapisało *Wykonano*, zadanie zachowuje datę, którą nadało mu *Wykonano*: popraw samo zadanie (*Edytuj* na jego karcie, *Ostatnio wykonano*).

### Miej to na oku

- **Przy każdym tankowaniu albo raz w miesiącu:** rzut oka na kafelek *Warsztat* pulpitu albo na kartę *Konserwacja*. Pierścień pokazuje, co jest zaległe i co wkrótce ma termin (w ciągu 30 dni lub 1000 km). Zaplanuj warsztat na to, co jest *wkrótce*.
- **Przypomnienia włączone.** W *Ustawienia → Użytkownik → Powiadomienia* aplikacja mówi ci *przed* terminem zadania (od 1 do 30 dni, jak wybierzesz), w dniu terminu i tydzień po – patrz [Kiedy cię powiadamiamy](#kiedy-cię-powiadamiamy).
- **Raz w roku**, na przykład przy badaniu technicznym: połóż faktury i książeczkę serwisową obok *Książki serwisowej*. Czy każda wizyta jest wpisana? Przegląd w [Kosztach](#koszty) pokazuje, ile w danym okresie kosztowały serwis, części i modyfikacje; sumy powinny zgadzać się z tym, co zapłaciłeś.
- **Przed sprzedażą samochodu:** *Książka serwisowa* z fakturami to dowód kompletnej historii. [Kopia zapasowa samochodu](#kopia-zapasowa-i-zarządzanie-samochodem) zachowuje książkę i jej dokumenty.

### Gdzie znajdę interwały dla mojego samochodu?

Aplikacja nie ma gotowych zadań, bo każdy samochód jest inny. Szukaj tutaj:

- **W książeczce serwisowej albo instrukcji obsługi** twojego samochodu. To wiarygodne źródło – dla twojego silnika i rocznika. Wielu producentów umieszcza też instrukcję na swojej stronie za darmo (często potrzebny jest numer identyfikacyjny pojazdu); szukaj marki, modelu i *instrukcja obsługi*.
- **Na wyświetlaczu samochodu.** Wiele nowszych samochodów samo wylicza następny serwis (z twojego stylu jazdy, jakości oleju, przejazdów) i pokazuje go w zestawie wskaźników. Wtedy interwał w twoim planie jest wskazówką: stosuj się do tego, co mówi samochód.
- **W twoim warsztacie.** Poproś o plan serwisowy dla twojego modelu, silnika i rocznika – warsztat ma tabele producenta.
- **Na stronach, które wymieniają harmonogramy konserwacji według marki i modelu.** Przydatne do szybkiego porównania, ale opisują typowy samochód: silnik, skrzynia biegów, rynek i rocznik zmieniają liczby. Sprawdź je z książeczką. Nie znamy jednej darmowej i kompletnej listy dla wszystkich marek we wszystkich językach.

Interwały w planie to **wartości orientacyjne**: ostatnie słowo mają samochód i twój warsztat.

## Nawigacja

**Pasek i *Więcej***

- Pasek zawiera *Pulpit*, do czterech wybranych przez ciebie stron i *Więcej*. Wszystko inne jest pod *Więcej*.
- *Integracje → Zarządzaj nawigacją* ustawia kolejność: pierwsze cztery strony siedzą na pasku, reszta w *Więcej*, w tej samej kolejności.
- Przesuń stronę, a kolejność jest twoja. *Resetuj* przywraca standard.
- **Standardowa kolejność** jest wszędzie taka sama (we wprowadzeniu, w integracjach, na pasku i w *Więcej*): **Przejazdy, Bezpieczeństwo, Mapa, Paliwo** (*Ładowanie* dla samochodu elektrycznego) na pasku. **Warsztat, Opony, Terminy, Koszty, Dokumenty** w *Więcej*. Strona ma wszędzie tę samą nazwę. Integracje i Wtyczki są zawsze na końcu.
- Strona, którą wyłączysz, znika z nawigacji.
- Czerwona kropka na stronie na pasku oznacza, że coś jest na tej stronie otwarte: zadanie z terminem, data, otwarte drzwi lub okno, komunikat samochodu albo aktualny kod usterki z jego najnowszego skanu diagnostycznego (nie starszego niż 30 dni). Kropka na *Więcej* znaczy to samo dla stron wewnątrz *Więcej*. Otwórz *Więcej*: ta sama kropka stoi na wierszu strony, na której coś jest otwarte.

**Strony z kartami**

- *Koszty* (przegląd, koszty stałe, faktury), *Warsztat* (konserwacja, książka serwisowa, części, modyfikacje) i *Dokumenty* (najpierw instrukcja, potem twoje [pliki](files.pl.md)) to po jednym wpisie z kartami.
- Każdy to JEDEN link. Każda jego strona nosi jako tytuł nazwę całej grupy. Pasek kart, każda z symbolem, prowadzi do pozostałych. Na telefonie tylko otwarta karta pokazuje swoją nazwę.
- Każdy to JEDNA integracja z JEDNYM przełącznikiem: cała albo żadna. Nie ma przełącznika dla części. Liczniki km i analiza należą do Przejazdów i nie mają własnego przełącznika.

**Kropka i aktualizacje**

- Pasek boczny pokazuje nazwę i hasło jako jedną całość.
- Kropka u jego dołu jest zielona, gdy wszystko jest aktualne. Jest bursztynowa, gdy Car Assistant albo pakiet ma aktualizację. Najedź, żeby poznać powód. Na szerokich ekranach nad nią pojawiają się linie *System vX* i *Wtyczki: n aktualizacji*.
- Na kafelku pakietu (*Integracje* albo *Wtyczki*) stuknij **Dostępna aktualizacja**. Okno pokazuje zainstalowaną i nową wersję oraz co jest nowe. Potem naciśnij *Aktualizuj teraz* albo *Anuluj* ([szczegóły](sources.pl.md#aktualizacja-pakietu)).

**Wewnątrz wtyczki albo integracji**

- *Wstecz* w nagłówku prowadzi do listy, do której należy pakiet (*Wtyczki* albo *Integracje*).
- Na tablecie lub komputerze ten wpis zostaje zaznaczony na pasku bocznym na każdej stronie pakietu.
- Strona, która ma własny wpis w *Więcej* (taka jak *Kodowanie*), zachowuje ten wpis zaznaczony. *Wstecz* prowadzi do *Więcej*.

## Logowanie, klucze dostępu i kod blokady
*Ustawienia → Użytkownik* zaczynają się kartą **Konto**: jak otwierasz aplikację – i jak nikt inny jej nie otwiera.

**Czy potrzebuję konta?** Nie, dopóki otwierasz Car Assistant tylko wewnątrz Home Assistant (z jego paska bocznego): Home Assistant już cię zalogował, a karta mówi *Tylko Home Assistant*. Potrzebujesz go, gdy aplikacja ma się otwierać **bezpośrednio** – przez adres IP twojego Home Assistant i port w twojej sieci domowej albo przez własny adres https z zewnątrz (patrz [Telefon i dostęp z zewnątrz](web-app.pl.md)). Dopóki nie istnieje pierwsze konto, ten bezpośredni dostęp zostaje zablokowany.

### Utwórz pierwsze konto

1. *Ustawienia → Użytkownik → Konto*: wpisz **nazwę użytkownika**, **hasło** i hasło jeszcze raz, potem naciśnij *Utwórz konto*.
2. To pierwsze konto to **administrator**; nie można go usunąć. Znaczek mówi teraz *Logowanie aktywne*, a adres bezpośredni pyta o nazwę i hasło.

**Zasady.** Nazwa użytkownika ma od 3 do 32 znaków – litery, cyfry, kropka, podkreślnik albo myślnik – i zaczyna się od litery albo cyfry. Hasło ma co najmniej 10 znaków i nie zaczyna się ani nie kończy spacją. Gdy tylko aplikacja jest osiągalna **z zewnątrz** (adres https jest zapisany w *Ustawienia → System*), obowiązują ścisłe zasady: co najmniej 12 znaków, co najmniej trzy z czterech rodzajów (małe litery, wielkie litery, cyfry, symbole) i nic prostego – żadnego popularnego słowa, nie twoje imię, nie tylko kilka różnych znaków. Strona mówi, co jest nie tak.

### Nazwa i hasło

Ołówki obok *Nazwy użytkownika* i *Hasła* otwierają małe okno. Nowe hasło pyta o stare; z zewnątrz nowa nazwa pyta też o hasło. *Wyloguj inne urządzenia* kończy każde inne twoje logowanie i zachowuje to; *Wyloguj* kończy to.

**Zapomniałeś hasła?** Otwórz Car Assistant **wewnątrz Home Assistant**, przejdź do *Ustawienia → Użytkownik → Konto*, naciśnij ołówek obok *Hasła* i zostaw stare hasło puste: Home Assistant już cię zalogował, więc tam nikt o nie nie pyta. Strona logowania mówi to samo.

### Klucze dostępu

Klucz dostępu loguje cię **bez wpisywania hasła**: telefon albo komputer sprawdza, że to ty (odcisk palca, twarz albo kod urządzenia). Jest opcjonalny, możesz mieć kilka, a hasło nadal działa.

1. Otwórz Car Assistant **bezpośrednio** przez własny adres https – klucza dostępu nie da się utworzyć wewnątrz panelu Home Assistant.
2. *Ustawienia → Użytkownik → Konto → Klucze dostępu*: naciśnij plus (*Utwórz*) i odpowiedz na to, o co pyta urządzenie.
3. Od teraz strona logowania oferuje *Zaloguj się kluczem dostępu*.

Każde urządzenie dostaje własny wpis; krzyżyk obok wpisu go usuwa. Administrator może usunąć wszystkie klucze dostępu danej osoby (patrz *Użytkownicy i administrator*).

### Kod blokady

Kod blokady to krótka liczba z **6 do 12 cyfr**. Blokuje **to urządzenie** po kilku minutach bezczynności (1, 5, 15 albo 60; 15, dopóki nie wybierzesz) i otwiera je ponownie – szybciej niż hasło. Nowe urządzenie nadal potrzebuje hasła, żeby się zalogować.

1. *Konto → Kod blokady → Utwórz*: wpisz liczbę dwa razy, wybierz minuty i wpisz swoje bieżące hasło (żeby mieć pewność, że to ty).
2. *Zablokuj teraz* blokuje od razu. Strona blokady mówi *Cześć ... – wpisz swój kod blokady*; *Zaloguj się hasłem* to wyjście, gdy go zapomnisz.
3. *Zmień* zmienia liczbę albo minuty, *Usuń kod blokady* go wyłącza.

Kod blokady należy do ciebie i do urządzenia. Istnieje tylko wtedy, gdy jesteś zalogowany bezpośrednio, nie wewnątrz panelu Home Assistant.

### Użytkownicy i administrator

*Konto → Użytkownicy* wymienia wszystkich, którzy mogą się logować, z ich kluczami dostępu i dniem ostatniego logowania.

1. *Dodaj użytkownika*: nazwa i pierwsze hasło. Powiedz o tym osobie – może zmienić oba w *Ustawienia → Użytkownik*.
2. *Zarządzaj* obok osoby: ustaw **nowe hasło** (każde logowanie tej osoby się kończy), **usuń klucze dostępu** albo **usuń** osobę. Administratora nie można usunąć.

Użytkownik pracuje z samochodami; tylko administrator zmienia to, co dotyczy całej aplikacji z zewnątrz: ustawienia *System*, źródła, wtyczki i ich tokeny, kopie zapasowe samochodu i użytkowników.

### Zablokowane logowania

Przy dostępie bezpośrednim każde błędne hasło jest liczone – na adres i na nazwę. Po **3, 5, 8 lub 10** błędnych próbach (5, dopóki nie wybierzesz) adres albo nazwa są blokowane na **5, 15, 30, 60 lub 240** minut (15, dopóki nie wybierzesz). Oba ustawiasz w *Ustawienia → System → Ochrona logowania*.

*Ustawienia → Użytkownik → Zablokowane logowania* wymienia to, co jest zablokowane, z pozostałymi minutami. *Odblokuj* wypuszcza jedno, *Odblokuj wszystkie* każde – najszybsze wyjście, gdy sam się zablokowałeś.

## Powiadomienia
Powiadomienia to **jeden system na osobę**, w *Ustawienia → Użytkownik → Powiadomienia dla Ciebie* – nic o nich nie ustawia się w *Samochód* ani *System*. Decydujesz o dwóch rzeczach: **dokąd** aplikacja może je wysyłać (raz na urządzenie) i **co** chcesz słyszeć (dla każdego samochodu osobno). Wszystko jest opcjonalne: nic nie jest wysyłane, dopóki urządzenie nie jest skonfigurowane i wiadomość nie jest włączona.

![Ustawienia → Użytkownik: po prawej karta Powiadomienia dla Ciebie – urządzenie, karty na samochód, pora dnia i wiadomości ogólne](screenshots/en/settings-user.png)

Powiadomienie niesie jako tytuł **nazwę samochodu** i jedną linię na wszystko, co mówi. Stuknięcie otwiera stronę, której dotyczy – *Konserwację*, *Terminy*, *Opony*, *Przejazdy*, *Paliwo* albo *Bezpieczeństwo* – albo przegląd samochodu, gdy dotyczy kilku rzeczy. To, co nie należy do żadnego samochodu, przychodzi z tytułem *Car Assistant*.

### Krok 1: włącz je dla swojego urządzenia

- **Z portem albo własnym adresem** (dostęp bezpośredni, patrz [Telefon i dostęp z zewnątrz](web-app.pl.md)): adres https musi być najpierw zapisany w *Ustawienia → System*. Otwórz Car Assistant tym adresem **na urządzeniu**, przejdź do *Ustawienia → Użytkownik → Powiadomienia* i naciśnij *Włącz na tym urządzeniu*; przeglądarka raz pyta, czy może pokazywać wiadomości – powiedz tak. Na iPhonie albo iPadzie najpierw dodaj aplikację do ekranu głównego (Safari: *Udostępnij → Dodaj do ekranu początkowego*) i otwórz ją stamtąd. *Wyślij test* pokazuje, że działa; lista wymienia twoje urządzenia, krzyżyk usuwa jedno.
- **Tylko wewnątrz Home Assistant** (bez ustawionego portu): wpisz nazwę *usługi powiadomień* swojego telefonu – z aplikacją Companion to `mobile_app_` i nazwa telefonu, na przykład `mobile_app_my_phone` – i naciśnij *Wyślij test*.

### Krok 2: wybierz, co słyszysz

Poniżej **każdy samochód ma kartę** (samochód, z którym pracujesz, jest otwarty pierwszy; przy wielu samochodach karty przewijają się na boki). Pod nią okrągłymi przełącznikami włączasz i wyłączasz każdy rodzaj wiadomości tego samochodu (*Tak* / *Nie*). Ostatnia karta, *Kolejne samochody*, to to, z czym startuje samochód, który dodasz później; dodany samochód dostaje swoją kartę sam, usunięty ją traci. *Ogólne* to osobne okno dla wiadomości, które nie dotyczą jednego samochodu (na przykład nowa wersja wtyczki). Identyczna wiadomość dociera do osoby tylko raz, a identyczne wiadomości zastępują się na urządzeniu.

Co mówi każda wiadomość i co możesz dla niej ustawić, jest w tabeli [poniżej](#co-mówi-każda-wiadomość). Pod przełącznikiem wiadomości, która ma ustawienie – niski zbiornik, plan tankowania – jego pole pojawia się, gdy przełącznik jest włączony; *Przed terminem* pojawia się pod przełącznikami terminów i konserwacji.

### Co mówi każda wiadomość

| Wiadomość | Kiedy ją słyszysz | Co możesz ustawić |
| --- | --- | --- |
| *Termin konserwacji* | dla każdego zadania planu, etapami: przed terminem, w dniu, tydzień po ([Kiedy cię powiadamiamy](#kiedy-cię-powiadamiamy)); otwiera *Konserwację* | *Przed terminem* |
| *Terminy (badanie techniczne, ubezpieczenie ...)* | te same etapy dla każdej daty kalendarza; otwiera *Terminy* | *Przed terminem* |
| *Przypomnienia integracji (na przykład dodatek do paliwa)* | gdy przypomnienie integracji ma termin i ponownie co trzy dni, dopóki ma termin | – |
| *Plan tankowania* | pytanie *Czy został dodany?* po tankowaniu i to, czego potrzebuje następne tankowanie ([Plan tankowania](#plan-tankowania)) | zasięg |
| *Komunikaty z samochodu* | każdy komunikat, który zgłasza samochód, każdy ponownie najwyżej co trzy dni, dopóki trwa; raz dla każdego kodu usterki, który jest nowy od poprzedniego skanu, z nazwą jego sterownika; otwiera *Bezpieczeństwo* | – |
| *Otwarte drzwi lub okna* | *2 drzwi lub okna są otwarte*, ponownie najwyżej co trzy dni, dopóki coś zostaje otwarte; otwiera *Bezpieczeństwo* | – |
| *Kończy się paliwo* / *Kończy się bateria* | raz, gdy wartość spadnie do twojego progu ([Niski zbiornik albo bateria](#niski-zbiornik-albo-bateria)) | poziom albo zasięg |
| *Zbyt niskie ciśnienie w oponach (względem zalecanego)* | *2 opony mają ciśnienie poniżej zalecanego* i które – ponownie, gdy inny komplet opon jest za niski, w przeciwnym razie najwyżej co trzy dni; otwiera *Opony* | – |
| *Przejazd się zakończył* | raz dla każdego przejazdu, który aplikacja zapisała sama (przejazd wpisany ręcznie nie jest zgłaszany); otwiera przejazd | – |
| *Wykryto tankowanie lub ładowanie - uzupełnij wpis* | raz dla każdego tankowania albo ładowania, które aplikacja zauważyła, ze wzrostem poziomu zbiornika lub baterii; stuknięcie otwiera jego kartę, gdzie skanujesz paragon albo dodajesz liczby | – |

### Kiedy cię powiadamiamy
**Terminy i konserwacja** podążają za kalendarzem, więc są zgłaszane **raz dziennie o godzinie, którą wybierzesz**: *Pora dnia* pod wiadomościami (od 6:00 do 22:00, w strefie czasowej systemu; zaczyna się od 8:00). Nic, co dzieje się teraz, nie jest wstrzymywane: przejazd, który się kończy, tankowanie albo ładowanie, które zauważono, i niski zbiornik albo bateria przychodzą od razu; wszystko inne, co aplikacja zauważa sama (ostrzeżenia samochodu, otwarte drzwi, ciśnienie w oponach), przychodzi o następnej pełnej godzinie. Przed wybraną godziną terminy i konserwacja nie są zgłaszane. Ostrzeżenie, które trwa – komunikat samochodu, otwarte drzwi, zbyt miękka opona, przypomnienie integracji – **nie jest powtarzane częściej niż co trzy dni**.

Każdy termin i każde zadanie konserwacji jest zgłaszane **etapami, każdy etap raz**:

1. **Przed terminem** – pierwsza wiadomość przychodzi, gdy jest tak blisko, jak wybrałeś: *1 dzień*, *3 dni*, *1 tydzień*, *2 tygodnie* albo *30 dni wcześniej* (zaczyna się od 30 dni). Każda osoba wybiera to dla każdego samochodu osobno, pod wiadomościami tego samochodu (a dla samochodów dodanych później w *Kolejne samochody*). Konserwacja w kilometrach jest liczona w dniach w tempie samochodu, tak jak robi to kafelek Warsztatu.
2. **W dniu terminu** – jedna wiadomość w dniu, w którym przypada.
3. **Tydzień po** – jeszcze jedna wiadomość, gdy jest siedem dni po terminie. Potem już nic: data, która zostaje otwarta miesiącami, nie przypomina co kilka dni. Zostaje na Pulpicie i na liście *Wszystkie terminy*, dopóki nie oznaczysz jej jako wykonanej.

Rzecz, którą widać po raz pierwszy już po terminie, jest zgłaszana raz, nie trzy razy. **Powtarzający się termin** ma te etapy dla każdej daty serii, z jednym wyjątkiem: gdy jego następna data nigdy nie jest dalej niż wybrany czas (mycie samochodu w każdą sobotę z *30 dni wcześniej*), wczesna wiadomość jest pomijana – powiedziałaby tylko to, co ostatnia – i jest zgłaszany w dniu terminu.

### Tylko to, co samochód potrafi powiedzieć
Samochód oferuje tylko te wiadomości, które mogą dostarczyć jego dane: żadnej wiadomości o oponach, zanim wtyczka albo encja nie zgłosi ciśnień, żadnej wiadomości o otwartych drzwiach bez danych o drzwiach i tak dalej. Kolejne pojawiają się, gdy tylko dotrą dane; to, co jest włączone, zostaje widoczne.

### Niski zbiornik albo bateria
*Kończy się paliwo* (*Kończy się bateria* dla samochodu elektrycznego) jest zgłaszane **raz**, gdy tylko samochód zgłosi wartość równą twojemu progowi albo niższą – nie co kilka godzin, dopóki jest niska.

1. Włącz wiadomość. Pod przełącznikiem wybierz *Według poziomu* (procent) albo *Według zasięgu* (kilometry) i wpisz liczbę. Puste oznacza żółty poziom samochodu (patrz [Dane pojazdu](#dane-pojazdu)).
2. Następna wiadomość przychodzi dopiero wtedy, gdy wartość wróciła powyżej progu o margines – na przykład po zatankowaniu albo naładowaniu: **5 punktów procentowych** powyżej poziomu albo – dla zasięgu – **jedna piąta ustawionego zasięgu, co najmniej 10 km**.

Każda osoba ustawia próg dla każdego samochodu osobno.

**Samochód z dwoma rodzajami energii** ma **dwie wiadomości**: *Kończy się paliwo* i *Kończy się bateria* (sformułowane według energii). Każda ma własny poziom i własny stan: spadek baterii nie zużywa wiadomości o zbiorniku. Wiadomość o drugiej energii jest wyłączona, dopóki jej nie włączysz, i otwiera kartę tej energii.

### Plan tankowania
*Plan tankowania* (pojawia się dla samochodu, którego integracja ma plan, który robisz sam, jak plan dodatków) mówi ci dwie rzeczy: pytanie *Czy został dodany?* zaraz po tankowaniu, przy którym coś zaplanowano – i ponownie co kilka dni, dopóki nie odpowiesz – oraz, **raz na każde tankowanie**, czego potrzebuje następne tankowanie, gdy zasięg spadnie poniżej twojej wartości (*Przygotuj to na następne tankowanie*). Pod przełącznikiem ustawiasz ten zasięg w km; puste oznacza zasięg, pod którym pokazuje się sam plan (szara liczba), *0* mówi ci, gdy tylko dodatek jest następny. Plan, który nie ma nic do dodania, nic nie mówi. Każda osoba ustawia zasięg dla każdego samochodu osobno.

### Wiadomości ogólne
Okno *Ogólne* zawiera to, co nie dotyczy jednego samochodu. Na razie ma jedną wiadomość: *Dostępna jest nowa wersja zainstalowanej wtyczki lub integracji* (*Przykładowa wtyczka: dostępna nowa wersja 1.2.0*). Przychodzi, gdy źródło oferuje nową wersję – o następnej pełnej godzinie, nie o twojej porze dnia – i jeszcze raz po trzech dniach, dopóki nie zaktualizujesz.

### Jeśli nic nie przychodzi
1. Naciśnij **Wyślij test**. Jest szary, dopóki żadne urządzenie (ani usługa powiadomień) nie jest skonfigurowane. Jeśli test dociera, droga jest w porządku, a powód leży w twoich wyborach (punkty od 4 do 6).
2. Karta mówi **Wymaga logowania: najpierw utwórz użytkownika**: powiadomienia należą do osoby z kontem. Utwórz pierwsze konto w *Ustawienia → Użytkownik → Konto* ([Utwórz pierwsze konto](#utwórz-pierwsze-konto)) i otwórz aplikację tym kontem.
3. **Z własnym adresem**: *Włącz na tym urządzeniu* jest szare, dopóki adres https nie jest zapisany w *Ustawienia → System*. Otwórz aplikację tym adresem na urządzeniu. *Ta przeglądarka nie może odbierać powiadomień*: użyj Safari, Chrome albo Edge. *Powiadomienia są zablokowane dla tej strony w ustawieniach przeglądarki*: zezwól na nie dla strony w ustawieniach przeglądarki i naciśnij *Włącz na tym urządzeniu* jeszcze raz. Na iPhonie albo iPadzie aplikację trzeba otwierać z jej ikony na ekranie głównym. *Zbyt wiele urządzeń – najpierw usuń jedno*: usuń stare urządzenie krzyżykiem na liście.
4. **Wewnątrz Home Assistant**: nazwa musi być usługą powiadomień, która istnieje – poszukaj w *Narzędzia deweloperskie → Akcje* `notify.mobile_app_...` i wpisz nazwę bez `notify.`.
5. **Test dociera, a wiadomości nie**: otwórz kartę samochodu i spójrz – czy wiadomość jest włączona *dla tego samochodu*? Czy samochód w ogóle ją oferuje ([Tylko to, co samochód potrafi powiedzieć](#tylko-to-co-samochód-potrafi-powiedzieć))? O zarchiwizowanym samochodzie nie powiadamiamy.
6. **Terminy i konserwacja** czekają na twoją *Porę dnia*, a data albo zadanie, które jest dalej niż *Przed terminem*, jeszcze nic nie mówi. Etap, który został zgłoszony, nigdy nie jest zgłaszany ponownie.

### Bez push przez Home Assistant
Z włączonymi czujnikami MQTT każdy samochód ma też w Home Assistant czujnik **Ostatnie powiadomienie** (*Ustawienia → System → Czujniki w Home Assistant*, domyślnie włączone). Pokazuje to, co aplikacja ogłasza dla samochodu – zawsze, bez konieczności ustawiania powiadomień – więc automatyzacja tam może to przekazać dalej, na przykład:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.my_car_last_notification
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: My car
      message: "{{ state_attr('sensor.my_car_last_notification', 'message') }}"
```

Nazwa encji zależy od nazwy twojego samochodu (szukaj *last notification* w Narzędzia deweloperskie → Stany).

## Aplikacja internetowa dla każdego samochodu
*Ustawienia → Użytkownik → Aplikacja internetowa dla jednego samochodu* wymienia link startowy na samochód. Otwórz link samochodu w Safari, stuknij *Udostępnij* i *Dodaj do ekranu początkowego*: aplikacja otwiera się wprost na tym samochodzie i pokazuje tylko ten samochód – bez przełącznika samochodów, bez listy pozostałych. Wymaga twojego własnego adresu https (*Ustawienia → System*).

## Powiększanie na telefonie
Strony zostają przy 100 %: ściśnięcie dwoma palcami i dwukrotne stuknięcie nie powiększają, więc nic nie przesuwa się przypadkiem – w przeglądarce i w aplikacji internetowej na ekranie głównym tak samo. Kto chce powiększać, włącza *Zezwalaj na powiększanie* w *Ustawienia → Użytkownik → Ustawienia osobiste*. Strona podąża za tym od razu i działa to w aplikacjach internetowych, które już są na ekranie głównym – nic nie trzeba konfigurować od nowa. Z portem wybór jest tylko twój, w przeciwnym razie to jedno ustawienie dla wszystkich.

- Stronę logowania zawsze można powiększać.
- Lupa samego telefonu nadal działa (iPhone: *Ustawienia → Dostępność → Zoom*; Android: *Ustawienia → Dostępność → Powiększanie*), tak samo jak ustawienie Chrome na Androidzie, które wymusza powiększanie na każdej stronie (*Ustawienia → Dostępność*).
- Mapy zachowują własne przyciski powiększania.

## Karta System, karta po karcie
*Ustawienia → System* zawierają to, co jest takie samo dla **każdego samochodu i każdej osoby**. Wewnątrz Home Assistant zmienić to może każdy, kto otwiera aplikację; przy dostępie bezpośrednim (port albo własny adres) tylko administrator. Karta zapisuje się od razu – nie ma *Zapisz* – chyba że ma własny przycisk.

- **System** (kafelki na górze), **Region**, **Aktualizacje**, **Czujniki w Home Assistant**, **Aplikacja nawigacyjna**, **Usługi online** i **Zainstaluj system od nowa** – poniżej.
- **Wygląd** – kolory całej aplikacji. Samochód może mieć własny (*Ustawienia → Samochód*), a z portem może go mieć każda osoba (*Ustawienia → Użytkownik → Ustawienia osobiste*); *Jak w systemie* podąża za tym.
- **Dostęp MCP** – [Dostęp MCP](mcp.pl.md).
- **Dostępne spoza Home Assistant** – port i adres https aplikacji: [Telefon i dostęp z zewnątrz](web-app.pl.md).
- **Kalendarz do subskrypcji** – [Terminy w twoim kalendarzu](#kalendarz-który-aktualizuje-się-sam).
- **Ochrona logowania** – [Zablokowane logowania](#zablokowane-logowania).
- **Diagnoza** – raport do szukania błędów: [Diagnoza](diagnosis.pl.md).
- **Kopia zapasowa i przywracanie** – plik .zip ze wszystkim z tego serwera: [Kopie zapasowe](backup.pl.md#2-kopia-systemu-wszystko).

### Kafelki na górze
Wersja, rozmiar danych, liczba samochodów i wpisów oraz to, czy Home Assistant i MQTT są połączone.

### Region
Wszystko, co zależy od tego, gdzie mieszkasz. Dotyczy całej aplikacji.

- **Język** – angielski, niemiecki albo polski (kolejne języki to pliki: [Tłumaczenie](translating.pl.md)). Strona wczytuje się ponownie.
- **Kraj** – decyduje o regule badania technicznego (kiedy przypada pierwsze, jak często następne) i o regionie karty awaryjnej. *Automatycznie* to kraj z Home Assistant, a bez niego kraj wynikający z języka. Nazwa terminu zostaje ogólna (*badanie techniczne / MOT / TÜV*). Tam, gdzie kraj nie ma reguły, żadna data nie jest szacowana.
- **Data** – kolejność dnia, miesiąca i roku, albo *Automatycznie* (zwykła kolejność języka). **Zegar** – 24 albo 12 godzin, albo *Automatycznie*.
- **Strefa czasowa** – *Automatycznie* to strefa czasowa Home Assistant; czas letni i zimowy podążają za nią same. Linia pod nią pokazuje czas taki, jaki ma teraz aplikacja.
- **Jednostki** – *Metryczny* (km, L, °C), *USA* (mi, gal, °F) albo *Wielka Brytania* (mi, gal, °C) oraz **waluta**. Wszystko jest **przechowywane** w kilometrach, litrach i zwykłych liczbach i tylko *pokazywane* w twoich jednostkach – więc możesz przełączać w każdej chwili bez przeliczania i bez utraty czegokolwiek.

### Aktualizacje
Nic nie jest pobierane samo, chyba że włączysz to tutaj.

- **Sprawdzaj źródła raz dziennie** zagląda do twoich źródeł, czy wtyczka albo integracja ma nową wersję ([Źródła i pakiety](sources.pl.md)).
- **Szukaj nowego Car Assistant raz dziennie** czyta jeden mały publiczny plik z numerem najnowszej wersji.
- **Sprawdź teraz** robi oba naraz.

Linia pod przełącznikami nazywa najnowszą znaną wersję, kiedy szukano i które pakiety mają aktualizację. Kropka u dołu paska bocznego robi się bursztynowa, gdy coś jest nowe (patrz [Nawigacja](#nawigacja)). Pakiet, który źródło oferuje po raz pierwszy – na przykład nowa integracja – jest tam także nazwany (*Nowe: 1 pakiet*), dopóki nie otworzysz karty *Dodaj*; to, co jest w ofercie przy starcie, nie jest nowością, a pakiet, który wymaga nowszego Car Assistant (`min_app`), jest ogłaszany dopiero wtedy, gdy twój jest dość nowy. Kopia standardowego źródła, która przyszła z aplikacją, nie potrzebuje połączenia; każde inne źródło jest czytane raz dziennie, dopóki przełącznik jest włączony. Sam Car Assistant jest aktualizowany w Home Assistant, jak każda aplikacja.

### Czujniki w Home Assistant
**Opcjonalnie.** Każdy samochód staje się urządzeniem w Home Assistant z czujnikami (przebieg, poziom paliwa, następny termin, koszty ...) dla twoich pulpitów i automatyzacji. Wymaga brokera MQTT – w Home Assistant aplikacji *Mosquitto broker*.

1. Włącz *Utwórz czujniki w Home Assistant*.
2. Zostaw *Użyj MQTT z Home Assistant* włączone: broker jest znajdowany sam, a linia mówi *Używany jest broker Home Assistant*. Gdy mówi, że żadnego nie znaleziono, zainstaluj w Home Assistant aplikację *Mosquitto broker* – albo wyłącz ten wybór i wpisz **własny broker**: wystarczy sam adres (`192.168.1.5` albo `mqtt://192.168.1.5:1883`); port 8883 lub `mqtts://` jest szyfrowany; bez logowania zostaw użytkownika i hasło puste.
3. *Co jest wysyłane* (rozwijana sekcja) wybiera grupy: wartości z samochodu, konserwacja i terminy, zużycie i koszt paliwa, więcej statystyk, pozycja na mapie Home Assistant. Wysyłane jest tylko to, co aplikacja naprawdę wie; grupa, którą wyłączysz, ponownie opuszcza Home Assistant.
4. *Powiadomienia jako czujnik* dodaje do każdego samochodu czujnik *Ostatnie powiadomienie* – patrz [Powiadomienia](#bez-push-przez-home-assistant).

**Samochód z dwoma rodzajami energii:** czujniki drugiej energii są nazwane według tego, czym jest (*Średnie zużycie prąd*, *Całkowity koszt paliwa prąd*; gaz samochodu dwupaliwowego zachowuje *... gaz*). Z włączoną grupą statystyk są też *Ostatnie zużycie gaz*, *Koszt na 100 km gaz* i *Całkowity koszt paliwa gaz*. *Zasięg elektryczny* i *Zużycie energii elektrycznej* pojawiają się, gdy samochód je zgłasza. Czujniki *Ostatnie tankowanie* i *Ilość z ostatniego tankowania* zawsze oznaczają pierwsze paliwo.

*Kontrola i konserwacja* (rozwijana sekcja) ma cztery pomocniki, każdy z objaśnieniem obok przycisku:

- *Sprawdź Home Assistant* wysyła wiadomość testową i sprawdza, czy dotarła, oraz pokazuje identyfikatory encji, które Home Assistant nadał czujnikom.
- *Wyślij ponownie* wysyła wszystkie czujniki jeszcze raz.
- *Odczytaj ponownie* odczytuje teraz na nowo wartości na żywo [wtyczki Home Assistant](home-assistant.pl.md).
- *Odbuduj czujniki* usuwa wszystkie czujniki z Home Assistant i wstawia je z powrotem. **Uwaga:** Home Assistant tworzy **nowe identyfikatory encji**, więc historia starych i każda automatyzacja, która używa ich identyfikatorów, przepadają. Samochód, któremu zmienisz nazwę, jest przebudowywany sam.

### Aplikacja nawigacyjna
Dokąd trafia cel, gdy naciśniesz *Rozpocznij trasę* – na mapie, przy stacji paliw, przy punkcie ładowania: *Automatycznie* (wtyczka samochodu, jeśli nawiguje; w przeciwnym razie Mapy Google) albo jedna z aplikacji z listy. Każdy może wybrać własną w *Ustawienia → Użytkownik → Ustawienia osobiste*; ta karta to wybór dla wszystkich, którzy tego nie zrobili.

### Usługi online
**Wyłączone, dopóki ich nie włączysz** – nic nie jest samo ładowane z internetu.

- **Pokaż informacje z mapy (mapa i nazwy miejsc)** ładuje kafelki mapy z OpenStreetMap.
- **Adres do nazw miejsc** (opcjonalnie) to serwer zgodny z Nominatim (https), który podaje też ulicę samochodu; puste oznacza tylko offline'ową listę miast.
- **Pokaż wyszukiwanie Google obok pól pojazdu** wstawia link do wyszukiwania w sieci obok pól, których rzadko znasz na pamięć.

Ustawienia cen paliw są na stronie Paliwo, za kołem zębatym.

### Zainstaluj system od nowa
*Zainstaluj system od nowa* usuwa **wszystkie dane tej aplikacji na zawsze** i zaczyna od nowa jak świeżą. **Najpierw pobierz kopię zapasową** (*Kopia zapasowa i przywracanie*, powyżej). Potem wpisz `RESET` i naciśnij *Usuń wszystko*; przeglądarka pyta jeszcze raz.

## Terminy w twoim kalendarzu

### Jeden termin
Mały przycisk kalendarza przy terminie wydaje plik `.ics` ze wszystkim, co aplikacja o nim wie: samochód z tablicą, rodzaj, dzień (termin, który nazywa tylko miesiąc, to ostatni dzień tego miesiąca, i tekst to mówi), to, czy jest wykonany, i twoje notatki – z dwoma przypomnieniami, na 14 dni i na dzień przed, o 9:00. Otwórz go na telefonie albo komputerze, a Kalendarz Apple, Kalendarz Google, Outlook albo dowolny inny kalendarz zaoferuje jego dodanie (Kalendarz Google w sieci: *Ustawienia → Importuj*). Termin zachowuje w pliku swoją tożsamość, więc dodanie go ponownie po zmianie aktualizuje wydarzenie, zamiast dodawać drugie. Przycisk u góry strony pobiera wszystkie otwarte terminy samochodu.

Powtarzający się termin niesie swoją regułę (`RRULE`), więc aplikacja kalendarza pokazuje także następne daty – ale tylko tam, gdzie reguła mówi to samo co aplikacja: liczona od zaplanowanego rytmu (nie od dnia wykonania), dzień (nie tylko miesiąc) i, dla miesięcy i lat, żadnego dnia po 28. (krótszego miesiąca mu brakuje). W przeciwnym razie plik zawiera jedną otwartą datę, a następna przychodzi z następnym pobraniem albo aktualizacją. Aplikacja kalendarza powtarza takie wydarzenie sama: odhaczenie terminu w Car Assistant nie zmienia wydarzenia, które już dodałeś.

### Kalendarz, który aktualizuje się sam
*Opcjonalnie, domyślnie wyłączony.* Otwarte terminy wszystkich twoich samochodów jako JEDEN kalendarz, który Kalendarz Apple, Kalendarz Google albo Outlook subskrybują i same utrzymują aktualny.

1. Najpierw zapisz adres https aplikacji w *Ustawienia → System → Dostępne spoza Home Assistant* ([jak](web-app.pl.md)). Aplikacja kalendarza nie potrafi się zalogować, więc może dotrzeć tylko tym adresem – bez niego nic spoza twojej sieci domowej nie dociera do aplikacji, a karta o tym mówi.
2. *Ustawienia → System → Kalendarz do subskrypcji* (administratorzy): włącz *Udostępnij kalendarz do subskrypcji*. Adres pojawia się z przyciskiem kopiowania; *Adres dla każdego samochodu* daje kalendarz tylko jednego samochodu.
3. Subskrybuj tym adresem. Kalendarz Apple: *Ustawienia → Kalendarz → Konta → Dodaj konto → Inne → Dodaj subskrybowany kalendarz*. Kalendarz Google w sieci: *Inne kalendarze → + → Z adresu URL*. Google pobiera adres z internetu i sprawdza go ponownie tylko co kilka godzin; Kalendarz Apple pobiera go z urządzenia.

**Adres zawiera sekret: kto go ma, czyta terminy każdego samochodu, razem z ich notatkami.** Nie publikuj go. *Nowy adres* kończy stary (każdy kalendarz, który subskrybował, musi subskrybować od nowa), a wyłączenie kończy go na zawsze. Sekret jest przechowywany zapieczętowany jak każdy inny sekret i w kopii zapasowej wędruje tylko z hasłem.

### Tylko gdy funkcja jest włączona
Przycisk i pliki istnieją tylko wtedy, gdy *Terminy* są włączone dla samochodu: samochód, który je wyłączył, nie jest w żadnym pliku ani kalendarzu, a przy wyłączonej funkcji w każdym samochodzie karta znika, a adresy odpowiadają *nie znaleziono*.

## Claude i MCP
Dzięki **dostępowi MCP** w *Ustawienia → System* możesz pozwolić Claude czytać – a jeśli pozwolisz, poprawiać – twoje wpisy z każdego miejsca: patrz [Dostęp MCP](mcp.pl.md).

## Archiwizacja i usuwanie
*Ustawienia → Samochód → Kopia zapasowa i zarządzanie*. **Archiwizuj** ukrywa samochód przed wyborem samochodu i Pulpitem; zostaje wyszarzony na dole strony *Pojazdy*, gdzie **Aktywuj ponownie** go przywraca. **Usuń** usuwa samochód i wszystkie jego dane na zawsze.

**Usuwanie wpisu** też jest kompletne: zabiera ze sobą wszystko, co dla niego powstało – dokument, z którego go zaksięgowano, ładowanie zmierzone przez samochód dla wpisu ładowania (z jego krzywą mocy), pozycje, z których powstał przejazd, a dla kosztu stałego wszystkie terminy jego umowy; plik usunięty w *Plikach* zabiera swój dokument. Nic nie zostaje niezauważone i nic samo nie wraca.

## Usługi opcjonalne (domyślnie wyłączone)
Nic nie opuszcza twojego serwera, chyba że włączysz to w *Ustawieniach*:

- **Informacje z mapy** (*System*): pokazują mapę lokalizacji z kafelkami OpenStreetMap, pobieranymi przez aplikację, **i** nazywają początek i koniec każdego przejazdu, więc dziennik pokazuje nazwy zamiast współrzędnych. Mapa jest domyślnie wyłączona.
- **Nazwy miejsc**: pochodzą z offline'owej listy miast świata i nie potrzebują internetu. Adres do nazw miejsc (serwer zgodny z Nominatim, tylko https) jest opcjonalny: jest pytany tylko wtedy, gdy informacje z mapy są włączone, nazywa miejsca dokładniej i podaje też ulicę samochodu.
- **Ceny paliw**: ustawiane na stronie paliwa kołem zębatym na górze (źródła cen według kraju, twoje własne klucze, wartości startowe). Dla Niemiec potrzebujesz **własnego** darmowego klucza z tankerkoenig.de – nie ma wbudowanego klucza.

## Tankowania i ładowania są zauważane
Dla samochodu, który zgłasza poziom zbiornika albo baterii, aplikacja sama zauważa tankowanie lub ładowanie.

### Tankowanie
Gdy poziom zbiornika skoczy o 15 punktów lub więcej, pojawia się niedokończony wpis paliwa (data, przebieg i wzrost są wypełnione) oraz karta na stronie paliwa z przyciskiem *Uzupełnij*.

1. Naciśnij *Uzupełnij*: wpis się otwiera.
2. *Skanuj* paragon albo *Wczytaj plik*, potem spójrz na wypełnione pola (przybliżona ilość z pojemności zbiornika jest tylko podpowiedzią w polu ilości).
3. Zapisz – to wszystko, a przypomnienie znika.

Przypomnienie znika też samo po trzech przejazdach albo trzech dniach; wpis zostaje i można go uzupełnić z jego karty w każdej chwili. Oznaczenie, że wpis został zauważony, jest przechowywane w danych samego wpisu, nigdy w twoich notatkach. Możesz o tym być powiadomiony w *Ustawienia → Użytkownik*: wiadomość otwiera wpis bezpośrednio (wiadomość o przejeździe otwiera ten przejazd, o drzwiach albo ostrzeżeniu samochodu stronę stanu), a web push nie potrzebuje do tego zapisanego adresu.

### Ładowanie (samochody z baterią)
Gdy samochód zaczyna się ładować, aplikacja otwiera *sesję ładowania* (czas, poziom baterii, najsilniejsza moc). Gdy się zatrzymuje, aplikacja dodaje niedokończony wpis (brakuje energii i ceny z rachunku; przybliżone oszacowanie energii pochodzi z pojemności baterii) i wymienia sesje na stronie. Uzupełnij wpis z rachunku, a sesja pokazuje prawdziwą energię, koszt, cenę za kWh i **straty ładowania** (rozliczone w stosunku do tego, co dotarło do baterii). Podsumowanie ostatnich 90 dni sumuje sesje, energię, koszt, średnią cenę i moc szczytową oraz porównuje ładowanie szybkie z wolnym.

## Kopia zapasowa
*Ustawienia → System → Kopia zapasowa i przywracanie* pobiera kopię wszystkiego i ją przywraca; *Ustawienia → Samochód → Kopia zapasowa i zarządzanie* robi kopię jednego samochodu (patrz [Kopie zapasowe](backup.pl.md)).
