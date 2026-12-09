# Podłączanie auta – prosta droga

[🇬🇧 English](connect.md) · [🇩🇪 Deutsch](connect.de.md) · 🇵🇱 Polski

**Nie musisz niczego podłączać.** Car Assistant działa dla auta, które nie jest z niczym połączone: wpisujesz stan licznika, tankowania i terminy – albo robisz im zdjęcie (patrz [Szybki wpis](guide.pl.md#szybki-wpis-przebieg-i-tankowania)). *Połączenie* oszczędza ci tylko pisania: auto, ładowarka lub usługa **sama mówi Car Assistant** stan licznika, poziom paliwa albo pozycję. Ta strona pokazuje sposoby, od najłatwiejszego do najbardziej wymagającego. Nic tutaj nie wychodzi do internetu, dopóki sam tego nie skonfigurujesz.

## Który sposób do mnie pasuje?

| Mam ... | Sposób | Nakład pracy |
|---|---|---|
| nic szczególnego, wpisuję | [Sposób 0: bez połączenia](#sposób-0-bez-połączenia) | żaden |
| auto, wallbox lub lokalizator, które są **już w Home Assistant** | [Sposób 1: wtyczka Home Assistant](#sposób-1-wtyczka-home-assistant) | około 10 minut, bez kodu |
| wtyczkę, którą ktoś napisał do mojego auta lub usługi | [Sposób 2: wtyczka ze źródła](#sposób-2-wtyczka-ze-źródła) | około 5 minut |
| własne urządzenie, skrypt lub usługę | [Sposób 3: własne urządzenie lub skrypt](#sposób-3-własne-urządzenie-lub-skrypt) | dla osób, które programują |
| dane z innej aplikacji (Fuelio, dziennik, plik GPX) | [import](#import-to-nie-podłączanie) | około 5 minut |

## Słowa, które spotkasz

- **Wtyczka** – połączenie z autem, ładowarką lub usługą internetową. Przynosi wartości i może przekazywać polecenia w drugą stronę. Wtyczka należy do **jednego auta** i ma własny *token*.
- **Integracja** – dodatkowa *strona* lub przypomnienie w aplikacji (na przykład plan dodatków do paliwa). Z niczym się nie łączy.
- **Źródło** – lista pakietów (wtyczek, integracji), które możesz zainstalować. Standardowe źródło jest w aplikacji; nic nie jest pobierane ze źródła, dopóki nie naciśniesz *Aktualizuj*.
- **Token** – długie tajne słowo, które mówi „to naprawdę jest wtyczka tego auta”. Pokazuje się **jeden raz**; aplikacja zachowuje tylko jego odcisk.
- **Plik połączenia** – mały plik z adresem Car Assistant, tokenem i ustawieniami wtyczki, przygotowany dla ciebie przy konfiguracji. Kładziesz go na urządzeniu, które wysyła dane.

## Sposób 0: bez połączenia

Wpisz albo sfotografuj: stan licznika na desce rozdzielczej, paragon za paliwo na stronie *Paliwo*, fakturę na stronie kosztów. Wszystko w [podręczniku](guide.pl.md) działa w ten sposób. Możesz podłączyć auto później w dowolnej chwili – to, co wpisałeś, zostaje.

## Sposób 1: wtyczka Home Assistant

Użyj jej, gdy **Home Assistant już zna twoje auto**: integracja producenta auta, lokalizator (na przykład aplikacja Companion na telefonie), wallbox, czujnik ciśnienia w oponach, pomocnik, do którego wpisujesz stan licznika. Dla każdej wartości mówisz Car Assistant, która encja Home Assistant ją dostarcza. Działa, gdy Car Assistant pracuje jako aplikacja w Home Assistant, a encje wybiera tylko administrator.

1. Otwórz auto i otwórz *Wtyczki* (wprowadzenie przy pierwszym uruchomieniu proponuje też *Home Assistant* w sekcji *Dodatki*).
2. Karta *Dodaj*: dotknij **Home Assistant**, przeczytaj, co robi, i naciśnij *Zezwól*. Jeśli startuje wyłączona, przełącz ją na *Aktywne*.
3. Otwórz jej *Ustawienia*. Wartości są wypisane w grupach – *Pojazd*, *Paliwo i zasięg*, *Bateria i ładowanie*, *Wallbox*, *Pozycja* ...
4. Kliknij w pole, na przykład stan licznika. Otworzy się lista **prawdopodobnych encji**: wpisz część nazwy, żeby zawęzić, i kliknij jedną.
5. Linia pod polem mówi, **co dostarcza w tej chwili** (`64 %`, `86010 km`). Jeśli coś jest nie tak, mówi to słowami (*Ta encja nie istnieje*, *Jednostka nie pasuje*). Potem *Zapisz*.

Od tej pory wartości przychodzą od razu, a nie co kilka minut. Wybierz tylko te wartości, na których ci zależy; reszta może zostać pusta.

**Typowe wybory.** Stan licznika: czujnik z klasą urządzenia *distance* albo pomocnik, który sam aktualizujesz. Pozycja i przejazdy: *device tracker* twojego telefonu lub auta oraz, jeśli jest, encja *zapłonu*. Wallbox: jego czujniki stanu, mocy i energii. Wszystko inne – jednostki, szczególne przypadki, przepisy dla lokalizatora Traccar – jest w [Wtyczce Home Assistant](home-assistant.pl.md).

## Sposób 2: wtyczka ze źródła

Wtyczkę, którą ktoś napisał dla **twojego auta lub usługi**, oferuje *źródło*.

1. *Wtyczki → Dodaj*. Kafelki pokazują, co oferują źródła (naciśnij *Aktualizuj*, jeśli nic nie ma: nic nie jest pobierane, zanim to zrobisz).
2. Dotknij kafelka. **Co robi** mówi, co pakiet wysyła do Car Assistant i co z niego czyta. Pakiet, który przynosi **własny program** lub **pliki**, pokazuje też, co może robić: przeczytaj to, potem *Zatwierdź i zainstaluj*. Zatwierdzasz dokładnie ten opis. *Aktualizacja*, którą naciśniesz sam, zachowuje to zatwierdzenie – nic nie aktualizuje się samo.
3. Przełącz ją na *Aktywne*, potem *Skonfiguruj*. Następuje przewodnik w trzech krokach: *Sprawdź* (czy wszystko gotowe?), *Token* (token jest tworzony i pokazany **jeden raz** – skopiuj go) i *Pliki* (plik połączenia dla urządzenia, które wysyła dane, z instrukcją).
4. Połóż plik tam, gdzie mówi instrukcja. Pierwsze wartości przychodzą, gdy urządzenie je wyśle.

**Instaluj pakiety tylko ze źródeł, którym ufasz** – pakiet z programem działa wewnątrz dodatku. Jak dodać źródło: [Źródła i pakiety](sources.pl.md).

## Sposób 3: własne urządzenie lub skrypt

Wszystko, co potrafi wysłać żądanie HTTPS, może zgłaszać się do Car Assistant: urządzenie w aucie, skrypt na małym komputerze, automatyzacja. Potrzebujesz **adresu** aplikacji z zewnątrz (patrz [dostęp z zewnątrz](web-app.pl.md)), **tokenu** i nazw pól [API wtyczek](api.pl.md).

1. Zainstaluj wtyczkę dla auta (*Wtyczki → Dodaj* albo *Zainstaluj plik* z własnym `plugin.json`) – ona daje autu token.
2. W jej konfiguracji (krok *Token*) utwórz token. Pokazuje się **jeden raz**: skopiuj go teraz i podaj swojemu programowi jako `Authorization: Bearer <token>`.
3. Wysyłaj wartości do aplikacji – [API wtyczek](api.pl.md) wymienia każde pole i podaje przykłady. [Zacznij tutaj](start-here.pl.md) uruchamia pierwszą wtyczkę w dziesięć minut. Skrypt może za ciebie napisać asystent AI: [Napisz wtyczkę z asystentem AI](plugin-ai.pl.md).

Jeśli zgubisz token, utwórz nowy: stary przestaje działać od razu, a nowy plik połączenia zastępuje stary.

## Import to nie podłączanie

Dane, które już masz w innej aplikacji, nie potrzebują połączenia: *Paliwo → Eksport i import → Importuj CSV* (Fuelio i inne), *Przejazdy → Importuj* (GPX, CSV dziennika jazdy) oraz kopia zapasowa innego Car Assistant (*Dodaj pojazd → Przywróć z kopii zapasowej*, patrz [Kopie zapasowe](backup.pl.md)).

## Czy to działa?

- **Kafelek** wtyczki mówi, kiedy ostatnio się zgłosiła; dostarczane przez nią wartości pokazują się na stronach auta (w danych pojazdu mają oznaczenie *z auta*).
- Strona **Informacje** wtyczki wymienia, co naprawdę zrobiła (adresy i nazwy pól, nigdy wartości); jej strona **Dziennik** pokazuje, co się działo ([Dzienniki](logs.pl.md)). Włączaj dziennik tylko na czas szukania problemu.
- Nadal nie działa? *Ustawienia → System → Diagnoza* zapisuje to, co wchodzi do aplikacji i z niej wychodzi, zanonimizowane ([Diagnoza](diagnosis.pl.md)).

## Gdy coś nie działa

| Co widzisz | Sprawdź |
|---|---|
| Lista encji jest pusta | nie można połączyć się z Home Assistant: wtyczka działa tylko wtedy, gdy Car Assistant pracuje jako aplikacja wewnątrz Home Assistant |
| Wartość się nie zmienia | linię pod polem (czy encja istnieje? czy jednostka pasuje?) i czy inna wtyczka nie zajęła już tej wartości ([jeden interfejs, jedna wtyczka](home-assistant.pl.md#jeden-interfejs-jedna-wtyczka)) |
| Stan licznika nie rośnie | liczba *niższa* niż najwyższa znana jest celowo ignorowana – popraw błędny odczyt w [Stanie licznika](guide.pl.md#przebieg) |
| Wtyczki ze źródła brakuje na liście | naciśnij *Aktualizuj*; źródło musi ją wymieniać w swoim `index.json` ([Źródła i pakiety](sources.pl.md)) |
| Urządzenie dostaje *401* | token jest błędny lub został zastąpiony: wczytaj nowy plik połączenia z kroku 3 konfiguracji |
