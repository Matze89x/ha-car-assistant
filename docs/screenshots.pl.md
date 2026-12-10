# Zrzuty ekranu

[🇬🇧 English](screenshots.md) · [🇩🇪 Deutsch](screenshots.de.md) · 🇵🇱 Polski

Tak wygląda Car Assistant w użyciu. Wszystkie obrazy pokazują **samochód demo ze zmyślonymi danymi** (diesel i samochód elektryczny z dwuletnią historią oraz mały samochód z niewielką ilością danych); żadnego prawdziwego pojazdu, żadnych prawdziwych miejsc. Samochód demo możesz utworzyć sam: *Dodaj pojazd → Po prostu zajrzyj* (*Spalinowy*, *Elektryczny* albo *Hybryda*). Zrzuty ekranu są w wersji angielskiej – aplikacja na nich wygląda tak samo po polsku, tylko z polskimi napisami.

## Pulpit

Samochód w skrócie: przebieg (z przyciskiem *Zmień przebieg*), zasięg, komunikaty samochodu, następne badanie techniczne, otwarte punkty i widżety, takie jak ostatni przejazd, paliwo i zużycie.

![Pulpit](screenshots/en/dashboard.png)

### Lokalizacja na prawdziwej mapie

Pod danymi samochodu **karta lokalizacji** pokazuje, gdzie samochód jest zaparkowany (albo że jedzie), na mapie w kolorach twojego wyglądu, oraz przycisk *Rozpocznij trasę*, który otwiera miejsce w twojej aplikacji nawigacyjnej (wybierasz ją w *Ustawienia → Użytkownik → Ustawienia osobiste*; do tego czasu są to Mapy Google). Kafelki mapy pochodzą z OpenStreetMap tylko wtedy, gdy na to pozwolisz (*Ustawienia → System*); wcześniej nic nie jest ładowane.

![Pulpit z mapą lokalizacji](screenshots/en/dashboard-map.png)

## Pulpit (elektryczny)

Ta sama strona dla samochodu elektrycznego: ładowanie, bateria i zasięg zamiast zbiornika.

![Pulpit (elektryczny)](screenshots/en/dashboard-ev.png)

## Szybki wpis: przebieg ze zdjęcia

Stuknij przebieg na pulpicie: obraca się w okienko. Wpisz liczbę albo stuknij aparat i sfotografuj dolną część zestawu wskaźników – serwer odczytuje liczbę (licznik dzienny i liczby na tarczach są ignorowane), pokazuje ją do sprawdzenia i zapisuje dopiero po naciśnięciu strzałki. Wtyczka nie jest potrzebna.

![Przebieg obrócony, odczytane zdjęcie zestawu wskaźników](screenshots/en/odometer-photo.png)

## Szybki wpis: tankowanie z paragonu

*Paliwo → plus* (albo *Uzupełnij* na karcie tankowania, które samochód zauważył): na górze formularza każdego tankowania stoją *Skanuj* (aparat) i *Wczytaj plik* (zdjęcie z biblioteki albo paragon w PDF). Data, stacja, paliwo, ilość, cena za jednostkę, suma i – gdy paragon go drukuje – przebieg są wypełniane i oznaczane; sprawdzane jest, czy ilość × cena = suma. Nic nie jest zapisywane przed *Zapisz*.

![Odczytany paragon paliwowy: formularz jest wypełniony](screenshots/en/fuel-scan.png)

## Formularz pojazdu: odczytany dowód rejestracyjny

*Dane pojazdu → ołówek*: przycisk *Skanuj* w nagłówku otwiera okno *Skanuj dowód rejestracyjny*, które odczytuje zdjęcie albo PDF dowodu (niemieckiego „Fahrzeugschein”) na twoim własnym serwerze. Wypełniane i oznaczane są tylko pola, które są jeszcze puste – to, co już jest wpisane, zostaje; żółte oznaczenie mówi, że odczyt nie był pewny. Następne badanie techniczne jest oferowane jako termin. Nic nie jest zapisywane przed *Zapisz*. Dowód na zdjęciu jest zmyślony.

![Odczytany dowód rejestracyjny: karta i oznaczone pola formularza](screenshots/en/registration-scan.png)

![Okno skanu z odpowiedzią](screenshots/en/registration-window.png)

## Import tankowań z innej aplikacji

*Paliwo → strzałki w prawym górnym rogu → Importuj CSV*: wybierz plik CSV z Fuelio (albo innej aplikacji), sprawdź, która kolumna jest czym – Car Assistant zgadł z nazw i pokazuje przykładową wartość obok każdego wyboru – i obejrzyj, co zostanie zapisane, zanim naciśniesz *Importuj*.

![Kolumny pliku przypisane do punktów tankowania](screenshots/en/import-columns.png)

![Sprawdzenie przed importem](screenshots/en/import-check.png)

## Paliwo

Wszystkie tankowania według miesięcy ze zużyciem i cenami – każde to paragon kasowy: data i stacja na górze, ilość i jej cena w jednej linii, szczegóły poniżej; stuknij je, żeby poprawić albo ponownie zeskanować paragon. Gdy poziom zbiornika samochodu skoczy, **karta komunikatu** *Wykryto tankowanie* prosi jednym przyciskiem o paragon; znika, gdy wpis zostanie zapisany, po trzech przejazdach albo po trzech dniach. **Wyszukiwanie stacji** na górze jest celowo proste: o paliwie decyduje samochód, promień to 15 km, każda stacja to jedna linia z nazwą, odległością i ceną, a najtańsza jest oznaczona na zielono.

![Paliwo](screenshots/en/fuel.png)

## Ładowanie (samochody elektryczne)

Dla samochodu elektrycznego strona paliwa to strona **Ładowanie**: sesje ładowania według miesięcy, a nad nimi **wyszukiwanie punktów ładowania** – wokół samochodu albo wokół ciebie, z wtyczkami i ich mocą, sortowane według odległości albo mocy, filtrowane przez *co najmniej 22 / 50 / 150 kW* i tylko z punktami, które mają wtyczkę używaną przez twój samochód (wtyczki wpisujesz w [paszporcie pojazdu](#paszport-pojazdu) w *Energii*); każdy wiersz ma przycisk *Rozpocznij trasę*. Nic nie jest pytane, zanim rozpocznie się wyszukiwanie, i nic nie idzie nigdzie poza źródło, które wybrałeś ([dostawcy punktów ładowania](charge-providers.pl.md)). To, czy punkt jest wolny *w tej chwili*, nie jest znane żadnemu otwartemu źródłu, więc strona tego nie mówi. Punkty ładowania na obrazie są zmyślone.

![Ładowanie: wyszukiwanie punktów ładowania](screenshots/en/charging.png)

## Hybryda plug-in (dwa rodzaje energii)

Samochód z dwoma rodzajami energii – hybryda plug-in, przedłużacz zasięgu, benzyna plus gaz – ma na stronie paliwa zakładkę dla każdego: *Paliwo* i *Ładowanie*, każda z własną listą, liczbami i formularzem w jednostce swojej energii. Strona startowa pokazuje drugi rodzaj energii jako pasek pod pierwszym (tu bateria pod zbiornikiem). Obrazy pokazują trzeci samochód demo, hybrydę plug-in.

![Hybryda plug-in: strona startowa ze zbiornikiem i baterią](screenshots/en/dashboard-hybrid.png)

![Zakładka Ładowanie hybrydy plug-in](screenshots/en/fuel-hybrid.png)

## Wszystkie połączenia wtyczek

*Wtyczki → Połączenia*: mapa z powiększaniem, z wtyczkami po lewej, **każdym kanałem API wtyczek** pośrodku – także otwartymi (puste pierścienie) – i tym, gdzie ląduje, po prawej. Powiększaj kółkiem myszy, przeciągaj, żeby przesunąć; kliknięcie wtyczki, kanału, miejsca albo linii otwiera poniżej wyjaśnienie, połączenia, surową wartość i ostatnie wartości z datą i godziną.

![Mapa połączeń z otwartym jednym kanałem](screenshots/en/connections-map.png)

## Ocena (koszty)

Ile samochód kosztuje w wybranym okresie: suma, udział paliwa, serwisu, modyfikacji, części i kosztów stałych, wykres dla okresu i lista każdego wpisu z ceną. Strona ma dwie zakładki: *Przegląd* i *Koszty stałe*.

![Ocena](screenshots/en/report.png)

## Faktury

Przycisk *Wczytaj dokument* stoi w prawym górnym rogu zakładki *Koszty stałe* i otwiera okno: *Skanuj* papier albo *Wczytaj* PDF, obraz albo skan (do dziesięciu plików naraz). Car Assistant czyta go na tym serwerze – nic nie jest nigdzie wysyłane – i prowadzi cię przez **trzy kroki**. *Anuluj* po lewej każdego kroku wyrzuca papier (po pytaniu); *Dalej* – w ostatnim kroku *Zapisz* – stoi po prawej. Nic nie jest zapisywane przed ostatnim krokiem.

![Okno przycisku Wczytaj dokument: co dzieje się z dokumentem i dwie drogi wejścia](screenshots/en/invoice-window.png)

**Krok 1 z 3 – Co odczytano?** Wszystko, co znaleziono, do obejrzenia – nic do wpisywania: data, suma (znacznik, gdy netto + VAT = suma), netto i VAT, nadawca, numer, przebieg – oraz to, co dodatkowo ma polisa, umowa albo paragon.

![Krok 1 z 3: co odczytano z faktury, do obejrzenia](screenshots/en/invoice.png)

**Krok 2 z 3 – W jakiej kategorii zapisać?** Jeden z kosztów jednorazowych albo jeden rodzaj kosztu stałego; ta, na którą wskazują słowa na papierze, jest oznaczona *Sugerowane*.

![Krok 2 z 3: kategoria, w której zapisywany jest papier](screenshots/en/invoice-category.png)

**Krok 3 z 3** to zwykły formularz tej kategorii ze wszystkimi polami – także pustymi – wypełnionymi z papieru (to, co odczytano, jest w ramce). *Zapisz* stoi po prawej.

![Krok 3 z 3: formularz wpisu serwisowego, wypełniony z faktury](screenshots/en/invoice-save.png)

## Przejazdy i analiza przejazdów

Strona otwiera się na przejazdach według miesięcy, z ostatnimi 30 dniami jako jednym wąskim paskiem na górze; lupa w nagłówku otwiera wyszukiwanie. Pozostałe grupy to zakładki: **Analiza**, **Liczniki km** i **Odczyty przebiegu**.

![Przejazdy](screenshots/en/trips.png)

**Analiza** (30 dni, 90 dni, rok, wszystko): przejazdy według rodzaju i długości, mapa cieplna dnia tygodnia i pory dnia oraz styl jazdy.

![Analiza](screenshots/en/trip-analysis.png)

**Odczyty przebiegu** miesiąc po miesiącu – wykres historii, na górze odczyty, które nie pasują, odczyt zgłoszony przez wtyczkę mówi o tym i nadal można go usunąć.

![Odczyty przebiegu](screenshots/en/trip-odometer.png)

### Przejazd na mapie

Stuknij przejazd, a otworzy się jego karta z dystansem, czasem trwania, średnią prędkością, szacunkiem zużycia i kosztu oraz **trasą na mapie na całą szerokość** – kolorowaną według prędkości od niebieskiego (wolno) przez zielony i żółty do czerwonego (od 130 km/h), z zaznaczonym początkiem i końcem. *Trasa jako GPX* eksportuje ją. Link może otworzyć przejazd bezpośrednio: `…/e/trips?open=<id>`.

![Przejazd na mapie](screenshots/en/trip-map.png)

## Książka serwisowa

Wizyty w warsztacie i naprawy z przebiegiem, kosztami i notatkami; stuknij kartę, żeby ją edytować. *Konserwacja*, *książka serwisowa*, *części* i *modyfikacje* to jeden wpis w *Więcej*, *Warsztat*, z paskiem zakładek – jak *Koszty* (przegląd, koszty stałe) i *Dokumenty i instrukcja*.

![Książka serwisowa](screenshots/en/service.png)

## Konserwacja i terminy

Zadania z interwałem, postępem i *Wykonano*; terminy z odliczaniem.

![Konserwacja](screenshots/en/tasks.png)

![Terminy](screenshots/en/appointments.png)

Kalendarz nad listą: miesiąc jako siatka dni (od poniedziałku, dzisiaj w kółku), terminy jako kolorowe kropki na telefonie i z nazwami na szerokim ekranie, te, które nazywają tylko miesiąc, jako chipy nad siatką; stuknięcie dnia pokazuje jego terminy, a *Dodaj termin* otwiera formularz z tym dniem.

![Kalendarz terminów z wybranym dniem](screenshots/en/appointments-calendar.png)

## Części, opony i pliki

![Części](screenshots/en/parts.png)

![Opony](screenshots/en/tires.png)

Opony mają jedną zakładkę na sezon; komplet nosi swoją nazwę jako nagłówek i, gdy jest na samochodzie, symbol tarczy. Modyfikacje to karty według roku, dodawane przyciskiem plus.

![Modyfikacje](screenshots/en/mods.png)

## Jeden kafelek powiadomień na każdej stronie

Pod każdym nagłówkiem strony stoi ten sam kafelek: wprowadzenie do strony z ⓘ – i komunikaty aplikacji: *Zapisano* (zielony), ostrzeżenia (żółte) i błędy (czerwone), zawsze w tym samym miejscu i w kolorach twojego wyglądu.

![Kafelek powiadomień](screenshots/en/notice.png)

![Pliki](screenshots/en/files.png)

Folder samochodu: własne foldery, wczytywanie z komputera albo telefonu (także z aparatu), otwieranie w aplikacji, zmiana nazwy, przenoszenie, pobieranie, zip – patrz [Pliki](files.pl.md).

## Bezpieczeństwo

Strona ma trzy zakładki: *Przegląd*, *Bezpieczeństwo* i *Diagnostyka*. Obraz pokazuje *Przegląd*: samochód z góry (otwarte drzwi i okna są czerwone) ze stanem centralnego zamka i obok niego kafelek skanu diagnostycznego – pierścień z liczbą kodów usterek i znaczniki tego, co od poprzedniego skanu jest *nowe*, *nadal jest* albo *zniknęło*. *Bezpieczeństwo* pokazuje dodatkowo każde drzwi i każde okno osobno oraz komunikaty samochodu; na zakładce *Diagnostyka* sam rozpoczynasz diagnostykę (*Rozpocznij diagnostykę*) i dostajesz okno dla każdego sterownika z jego kodami usterek.

![Bezpieczeństwo](screenshots/en/security.png)

## Paszport pojazdu

Wszystko o samochodzie w grupach, VIN z przyciskiem kopiowania i wyposażenie.

![Paszport pojazdu](screenshots/en/passport.png)

## Więcej, wtyczki i O aplikacji

![Więcej](screenshots/en/more.png)

![Wtyczki](screenshots/en/plugins.png)

![O aplikacji](screenshots/en/about.png)

## Kodowanie: sterowniki

*Więcej → Kodowanie* (integracja *Kodowanie*): jedna karta na sterownik z jego adresem, nazwą, numerami części i kodowaniem jako bajtami. Kodowanie fabryczne jest zapisywane raz; bieżące jest porównywane bajt po bajcie, a zmieniony bajt pokazuje, czym był. Otwórz sterownik, a jego pierwszy bajt jest już wybrany; stuknij zmieniony bajt, a otworzy się jako osiem bitów (fabryczne i nowe) z notatką dla każdego bitu – a bity, które należą do siebie, można połączyć w jedną grupę z jedną nazwą. Sterowniki na obrazie są zmyślone.

![Strona Kodowanie: zmieniony bajt otwarty jako osiem bitów](screenshots/en/coding.png)

## Ustawienia wtyczki: dziennik i odinstalowanie

Strona ustawień wtyczki kończy się dwiema kartami. **Dziennik:** *Pokaż dziennik* to przycisk w prawym górnym rogu; *Zapisuj więcej w dzienniku* to przełącznik, a dni (1, 3 albo 7) stoją pod nim w tym samym bloku – czekają tam, gdy przełącznik jest wyłączony, i idą z nim, gdy zostanie włączony. **Odinstaluj** to strefa niebezpieczna: czerwona krawędź, wprost powiedziane, co zostanie utracone, i pytanie, które nazywa wtyczkę, zanim cokolwiek zostanie usunięte.

![Karta dziennika wtyczki: przycisk pokazujący dziennik, przełącznik z jego dniami](screenshots/en/plugin-log.png)

![Karta odinstalowania](screenshots/en/plugin-uninstall.png)

![Pytanie przed usunięciem wtyczki](screenshots/en/plugin-uninstall-dialog.png)

## Plan dodatku: twój własny plan dodatków do paliwa

*Więcej → Dodatek* (integracja *Dodatek*): *(i)* w prawym górnym rogu (otwiera *Jak to działa* w oknie), pytanie *Czy dodano?* po tankowaniu, przy którym planowano dodatek, runda jako pierścień z następnym tankowaniem obok, punkty rundy jako kafelki na całą szerokość (następny obrysowany, stuknięcie robi następnym tankowaniem inny – strona najpierw pyta) i historia z datą, przebiegiem i *dodano / nie dodano*. Trzy okna *Dodatki* (po jednej linii: nazwa, ilość w ml albo l), *Punkty tankowania* i *Przypomnienie* mają każde własne *Edytuj* i *Zapisz* (tu wszystkie trzy są otwarte) – (zasięg, poniżej którego widżet na Pulpicie mówi, czego potrzebuje następne tankowanie, i droga do powiadomienia). Nazwy na obrazach są zmyślone.

![Plan dodatku: pytanie, punkty jako kafelki, historia](screenshots/en/additive-plan.png)

![Plan dodatku w trybie edycji: punkty jako wiersze, dodatki, przypomnienie](screenshots/en/additive-plan-edit.png)

![Okno Jak to działa, otwarte przez (i)](screenshots/en/additive-plan-info.png)

![Widżet na Pulpicie z otwartym pytaniem](screenshots/en/additive-widget.png)

## Pierwszy start: wprowadzenie

Pięć kroków oprowadza cię po aplikacji. **Krok 2** to przegląd sześciu miejsc i trzech obietnic; **krok 4** pyta, czego chcesz używać: każda funkcja ma jednolinijkowe wyjaśnienie i na początku jest włączona – wyłącz to, czego nie potrzebujesz, zmień to w każdej chwili w *Więcej → Integracje*, wyłączona funkcja jest tylko ukryta. Na samym dole, pod *Dodatkami*, czekają wtyczka Home Assistant i integracja Kodowanie, obie wyłączone. **Zakończenie** oferuje potem pierwsze kroki.

| Przegląd | Czego chcesz używać? | ... i na samym dole | Wszystko gotowe |
|---|---|---|---|
| <img src="screenshots/en/mobile-welcome.png" alt="Pierwszy start: przegląd" width="220"> | <img src="screenshots/en/mobile-functions.png" alt="Pierwszy start: czego chcesz używać?" width="220"> | <img src="screenshots/en/mobile-functions-extras.png" alt="Pierwszy start: dodatki na samym dole" width="220"> | <img src="screenshots/en/mobile-start-done.png" alt="Pierwszy start: wszystko gotowe" width="220"> |

## Aktualizacja pakietu

Stuknij **Dostępna aktualizacja** na kafelku integracji albo wtyczki: okno nazywa zainstalowaną i dostępną wersję, pokazuje, co nowego (lista zmian pakietu, przewijana wewnątrz okna) i pyta *Aktualizuj teraz* albo *Anuluj*. Obrazy pokazują zmyślony pakiet.

<img src="screenshots/en/update-window.png" alt="Okno aktualizacji pakietu" width="320">

## Karta wallboxa

Na stronie Ładowanie samochodu elektrycznego, gdy tylko wallbox powie Car Assistant, co robi ([wtyczka Home Assistant](home-assistant.pl.md#wallbox) albo inna wtyczka): bateria jako pierścień z celem jako znacznikiem, moc na tle tego, co wallbox może dać, liczby ładowania i krzywa mocy. Obrazy pokazują zmyślone wartości.

![Karta wallboxa na stronie Ładowanie](screenshots/en/wallbox.png)

<img src="screenshots/en/mobile-wallbox.png" alt="Karta wallboxa na telefonie" width="260">

## Ustawienia: Użytkownik, Samochód, System

Ustawienia mają trzy zakładki. **Samochód** dotyczy samochodu pokazanego pod tytułem (ikona, zdjęcie i wideo, wygląd, kopia zapasowa); **Użytkownik** dotyczy ciebie (logowanie, twoje urządzenia i powiadomienia, JEDNO okno *Ustawienia osobiste* z samochodem startowym, wyglądem, rozmiarem listy i twoją aplikacją nawigacyjną, link startowy dla każdego samochodu dla aplikacji internetowej); **System** dotyczy całej aplikacji (język, jednostki, wygląd, czujniki, dostęp MCP, źródła, adres, kopia zapasowa).

![Ustawienia: Użytkownik](screenshots/en/settings-user.png)

![Ustawienia: Samochód](screenshots/en/settings-car.png)

![Ustawienia: System](screenshots/en/settings-system.png)

## Wyglądy

Klasyczny czerwony wygląd i wyglądy z własnym kolorem (jasny, ciemny, automatyczny) – dla całej aplikacji albo tylko dla jednego samochodu.

| Klasyczna czerwień | Jasny | Ciemny | Automatyczny |
|---|---|---|---|
| <img src="screenshots/en/design-classic.png" alt="Klasyczna czerwień" width="220"> | <img src="screenshots/en/design-light.png" alt="Jasny" width="220"> | <img src="screenshots/en/design-dark.png" alt="Ciemny" width="220"> | <img src="screenshots/en/design-auto.png" alt="Automatyczny" width="220"> |

## Na telefonie

Na telefonie pasek boczny staje się paskiem u dołu (Pulpit, do czterech stron do wyboru, Więcej); karty układają się w jednej kolumnie.

| Pulpit | Paliwo | Przejazdy |
|---|---|---|
| <img src="screenshots/en/mobile-dashboard.png" alt="Pulpit" width="260"> | <img src="screenshots/en/mobile-fuel.png" alt="Paliwo" width="260"> | <img src="screenshots/en/mobile-trips.png" alt="Przejazdy" width="260"> |

| Ocena | Więcej | Ustawienia: Samochód |
|---|---|---|
| <img src="screenshots/en/mobile-report.png" alt="Ocena" width="260"> | <img src="screenshots/en/mobile-more.png" alt="Więcej" width="260"> | <img src="screenshots/en/mobile-settings-car.png" alt="Ustawienia: Samochód" width="260"> |

| Przejazd na mapie | Opony | Faktura, krok 1 |
|---|---|---|
| <img src="screenshots/en/mobile-trip-map.png" alt="Przejazd na mapie" width="260"> | <img src="screenshots/en/mobile-tires.png" alt="Opony" width="260"> | <img src="screenshots/en/mobile-invoice.png" alt="Faktura, krok 1: co odczytano" width="260"> |

| Faktura, krok 2 | Faktura, krok 3 |
|---|---|
| <img src="screenshots/en/mobile-invoice-category.png" alt="Faktura, krok 2: kategoria" width="260"> | <img src="screenshots/en/mobile-invoice-save.png" alt="Faktura, krok 3: formularz, wypełniony" width="260"> |

Więcej: [Instrukcja użytkownika](guide.pl.md) · [Instalacja](install.pl.md) · [Dostęp MCP](mcp.pl.md)
