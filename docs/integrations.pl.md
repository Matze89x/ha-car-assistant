# Integracje

[🇬🇧 English](integrations.md) · [🇩🇪 Deutsch](integrations.de.md) · 🇵🇱 Polski

**Integracja** to dodatek, który jest *dodawany do systemu*: strony, przypomnienia, kafelki i ustawienia dla samochodu, opisane w pliku `plugin.json`. Włącza się ją, konfiguruje i usuwa na stronie *Integracje*.

**Integracja nie ma API ani tokenu.** Nie rozmawia z samochodem ani ze światem zewnętrznym i nie wywołuje [API wtyczek](api.pl.md). Wszystko, co łączy coś z zewnątrz (samochód, chmurę producenta, usługę internetową, urządzenie), to **[wtyczka](plugins.pl.md)**; tylko wtyczka wysyła wartości przez API wtyczek. Integracja może później poprosić wtyczkę o informacje (wtyczka oferuje interfejs), nigdy odwrotnie.

Wbudowane dziś: Home Assistant (powiązania encji), MQTT discovery, powiadomienia, **Mapa** (patrz niżej).

**Zbuduj własną:** każdy może napisać integrację – to opis, więc nie potrzeba kodu (patrz niżej). Tylko gdy integracja potrzebuje własnej strony jako narzędzia wewnątrz dodatku (`kind: "frame"`), może nieść [usługę](plugins.pl.md#wtyczki-z-usługą). Podziel się nią ze społecznością na GitHub ([Źródła](sources.pl.md)).

## Strony (integracja bez kodu)

Integracja może opisać **strony** w swoim `plugin.json`. Car Assistant je rysuje, przechowuje wpisy dla każdego samochodu, a wpisy są częścią kopii zapasowej pojazdu. Nic z pakietu nie jest wykonywane – to tylko opis, więc każdy może go napisać.

```json
{
  "id": "my-stations", "kind": "integration", "name": "Stations", "version": "1",
  "icon": "play-circle-outline", "nav": true,
  "l10n": { "de": { "name": "Sender" } },
  "pages": [{
    "id": "list", "title": "Stations", "item": "Station", "sortable": true, "empty": "Nothing here yet.",
    "l10n": { "de": { "title": "Sender", "empty": "Noch nichts hier." } },
    "fields": [
      { "key": "name", "label": "Name", "type": "text", "required": true, "role": "title" },
      { "key": "url",  "label": "Stream", "type": "url", "required": true },
      { "key": "on",   "label": "On", "type": "bool" }
    ]
  }]
}
```

- **`icon`**: nazwa z zestawu ikon aplikacji (nieznane nazwy stają się puzzlem). **`nav`**: oferuj stronę w nawigacji (jest wymieniona w *Więcej* każdego samochodu, w którym integracja działa).
- **Strona**: `id`, `title`, `item`, `empty` (tekst pustej listy), `sortable` (w górę / w dół), `order` (`{"by": "date", "dir": "desc"}`: lista jest sortowana według tego pola, od najnowszego przy `desc`; wtedy nie ma ręcznego przesuwania w górę / w dół), `fields` (do 20), do 6 stron (kilka stron dostaje pasek kart).
- **Pole**: `key`, `label`, `help`, `required`, `role` (`title` albo `subtitle`: nagłówek wpisu) i `type`: `text`, `textarea`, `number`, `bool`, `select` (z `options`), `url` (http/https), `hex` (pary 0-9 A-F), `date` (wybór daty, zapisywany jako `YYYY-MM-DD`, pokazywany w formacie daty serwera) i `secret` (patrz niżej).
- **`once`**: gdy wtyczka zapisuje wpis, pole zachowuje swoją pierwszą wartość (na przykład wartość oryginalną); osoba może ją zmienić w każdej chwili. **`compare`** (w polu `hex`): pokazywane bajt po bajcie na tle innego pola hex, zmienione bajty zaznaczone.
- **`group`** (krótka nazwa, do 40 znaków) i **`group_icon`** (nazwa ikony, czytana z pierwszego pola grupy): pola, które następują po sobie z tym samym `group`, stoją razem w formularzu nowego wpisu i w *Edytuj dane*. Każda grupa to podokno z paskiem nagłówka (jej ikona i nazwa); pola w środku nigdy nie są szersze niż dwie kolumny (jedna kolumna na małym telefonie). Strona, której pola nie mają grupy albo mają tylko jedną, pokazuje swoje pola bez podokien. Ułóż pola tak, jak mają się czytać grupy.
- **`l10n`**: teksty dla każdego języka (`name`, `description`, `title` / `item` / `empty` strony, `label` / `help` / `group` pola); brakujące tłumaczenie pokazuje oryginał.
- Integracja ma **przełącznik włącz / wyłącz** na swojej karcie (i na liście w *Zarządzaj nawigacją*): po wyłączeniu jej strona i jej wpis w *Więcej* znikają, a karta nie oferuje *Otwórz*; wpisy są zachowane i wracają po ponownym włączeniu. To, czy stoi na pasku, czy w *Więcej*, wybiera się w *Zarządzaj nawigacją*.
- **Strona ustawień** integracji zawiera tylko jej ustawienia. Nie ma dziennika (nic z integracji bez `service` nie działa), karty dla paska (kolejność paska i *Więcej* wybiera się w *Zarządzaj nawigacją*) ani *Odinstaluj* (to jest na jej karcie na liście). Wtyczka zachowuje wszystkie trzy.
- Wtyczka tego samego samochodu czyta wpisy przez `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` ([API wtyczek](api.pl.md)).

Oficjalne przykłady są w [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources): *Kodowanie* (sterowniki, wartość fabryczna obok bieżącego kodowania), *Dodatek do paliwa* (plan dla dodatku do paliwa) i *Awaria i wypadek* (karta awaryjna, listy kontrolne, kontakty i protokoły).


### Kody dostępu (`secret`)
Pole `secret` przechowuje kod, który nie może się walać: kod logowania albo odblokowania, na przykład do sterownika. We wpisie jest **ukryty** (`••••••`), dopóki ktoś nie naciśnie *Pokaż* (strona ładuje się wtedy ponownie z widocznym kodem i nigdy nie jest buforowana); w formularzu pole jest puste, a **puste pole zachowuje zapisany kod** (pole wyboru go usuwa). Kod **nigdy** nie trafia do tekstu wyszukiwania, **nigdy** nie jest wysyłany do wtyczki (`GET` pomija pole, `POST` je ignoruje) i **nie ma go w zwykłej kopii zapasowej**: kody wędrują w kopii tylko wewnątrz jej zaszyfrowanego bloku sekretów, tworzonego z hasłem ([kopie zapasowe](backup.pl.md)) – dawny drugi plik z kodami otwartym tekstem zniknął ze strony (`/v/<car>/backup.zip?codes=1` nadal go tworzy). Kopia zapasowa systemu jest taka sama: jej kody są w bloku. Pola `secret` nie można użyć do `order`.

### Szczegóły strony
- **Druga lista** nie potrzebuje niczego szczególnego: dodaj kolejną stronę (do 6, pasek kart). Historia, na przykład, to strona z polem `date`, `order` według niego i `search: true`.
- Strona z **dwoma polami `title`** pokazuje pierwsze jako krótką plakietkę z przodu (adres, numer), a drugie jako nazwę; pola `subtitle` tworzą drugą linię.
- Strona z polem **`compare`** dostaje dla każdego wpisu zwijany wiersz: oryginał (pokazany jako *fabryczne*) w JEDNEJ linii, pod nim bieżące bajty (tylko zmieniony bajt pokazuje swoją starą wartość), a dla stuniętego bajtu – jeden pod drugim – jego bity fabryczne i bieżące, osiem **bitów z polem wyboru i notatką każdy** (pierwszy bajt jest wybierany, gdy wiersz się otwiera), oraz **grupy** bitów, które należą do siebie: ich wiersze łączą się w jeden blok z JEDNĄ notatką (nazwą grupy) pośrodku, wartością jako liczbą i *Rozwiąż*; bajt może mieć kilka grup. Notatki i grupy są zachowywane razem z wpisem, liczba zmienionych bajtów, **Nowe = fabryczne**, pole wyszukiwania i **Tylko zmienione**. Zmiany są zapisywane tylko przez własny przycisk **Zapisz** wpisu; **Resetuj** cofa to, co nie jest zapisane. `search: true` dodaje pole wyszukiwania do każdej strony.
- Pola o nazwie `notes` (`textarea`) i porównywane pole `hex` są edytowane wprost w wierszu; każde inne pole siedzi za *Edytuj dane*.

### Import (`import`)
Integracja ze stronami może oferować **import**: `"import": ["logs"]` (tylko integracje; `logs` to dziś jedyny identyfikator: „dzienniki diagnostyczne, które aplikacja potrafi czytać”). Strona dostaje wtedy przycisk **Importuj**, który otwiera jedno okno z trzema krokami:

1. **Twój dziennik**: plik jest upuszczany w oknie albo wybierany – o niczym więcej nie trzeba decydować. Aplikacja ustala **po zawartości**, jakiego rodzaju to dziennik.
2. **Sprawdzenie**: co plik zawiera i co by się stało z każdym wpisem (nowy, uzupełniony, bez zmian, nie odpowiedział); nowy wpis można przemianować, każdy wpis można pominąć, a dodatkowe strony (podsterowniki, odczyty, historia) można wyłączyć. Nic jeszcze nie zostało zapisane.
3. **Import** z paskiem postępu, a potem to, co z niego wyszło – i komunikat na stronie: wszystko jest, wszystko jest z uwagami albo się nie udało (wtedy nic nie zostało zmienione).

Dziennik, którego żaden czytnik nie zna, to nie tylko błąd: okno oferuje **przygotowaną notatkę na GitHub** (zwykły link, aplikacja niczego nie wysyła). Zawiera tylko pierwsze linie pliku, z każdą liczbą zamienioną na zera i każdą nazwą, adresem i długim kodem zamazanymi; osoba czyta ją najpierw w oknie, a potem jeszcze raz na GitHub, gdzie sama ją wysyła. Tak powstaje czytnik nowego formatu: z takiej notatki i zmyślonego przykładu formatu.

Jak to działa, żeby można było napisać dla tego pakiet:

- **Czytnik jest w aplikacji, model danych jest twój.** Aplikacja ma dziś jeden czytnik, dla tekstowych dzienników programu diagnostycznego (skan wszystkich sterowników, dziennik zmian kodowań i adaptacji); strony i pola, które wypełnia, to te z twojego pakietu, znajdowane po **identyfikatorze strony**: `units` (sterowniki), `subunits`, `readings` i `history`, z kluczami pól oficjalnej integracji *Kodowanie*. Pakiet bez takiej strony nadal importuje to, co ma, i mówi, co pominął. Kolejny czytnik to jeden format więcej w aplikacji: każdy pakiet, który oferuje `logs`, ma go z następną wersją aplikacji, nic nie trzeba zmieniać w twoim pakiecie.
- **Jeden przebieg, raz.** To, co pokazuje sprawdzenie, to to, co robi import (ta sama funkcja działa w obu przypadkach). Całość jest zapisywana w **jednej transakcji**: udaje się w całości albo zostawia samochód takim, jaki był.
- **Nic nie jest opróżniane ani usuwane.** Istniejący wpis jest uzupełniany, nigdy opróżniany: jego nazwa, notatki, kod dostępu i wartość fabryczna zostają; fakty techniczne podążają za *nowszym* odczytem, *starszy* odczyt niczego nie zmienia. Zmienione kodowanie jest zachowywane jako linia historii z datą odczytu. Ten sam plik dwa razy za drugim razem niczego nie zmienia.
- **Plik nie jest zachowywany.** Czeka najwyżej 2 godziny w osobnym folderze, związanym z samochodem i integracją, i jest usuwany po udanym imporcie. Jego numer pojazdu jest tylko porównywany z numerem samochodu (ostrzeżenie) i nigdy nie jest zapisywany.
- Najwyżej 200 wpisów i 3000 zmian na plik, 6 MiB; strona, która jest pełna, pomija resztę i mówi o tym.

## Przypomnienia i widżety

Integracja może opisać **przypomnienia**: „ponownie po N kilometrach” albo „po N tankowaniach”. Liczby pochodzą z własnych ustawień integracji, więc każdy użytkownik decyduje (1000, 2000, 3000 km ...). Nic się nie dzieje, dopóki integracja nie jest zainstalowana i uruchomiona.

```json
"settings": [
  { "key": "mode", "label": "Remind me", "type": "select", "default": "km",
    "options": [{ "value": "km", "label": "after kilometres" }, { "value": "refuels", "label": "after refuels" }] },
  { "key": "every_km", "label": "Every ... km", "type": "number", "default": "1000" },
  { "key": "every_refuels", "label": "After ... refuels", "type": "number", "default": "2" }
],
"reminders": [{
  "id": "additive", "title": "Add fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "mode_setting": "mode", "km_setting": "every_km", "refuels_setting": "every_refuels",
  "l10n": { "de": { "title": "Additiv nachfüllen" } }
}]
```

- Ustawienie może mieć **`default`** (czym jest, dopóki użytkownik tego nie zmieni) i teksty `l10n` (`label`, `help`).
- **`mode_setting`** nazywa ustawienie, które przechowuje `km` albo `refuels`; bez niego reguła używa istniejącego ustawienia kilometrów albo tankowań.
- Aplikacja liczy kilometry z licznika przebiegu, a tankowania z wpisów paliwa; **Wykonano** zaczyna liczenie od nowa.
- Działająca integracja z przypomnieniem dostaje **kartę na stronie Paliwo** i **widżet na Pulpicie** (przesuwany i przełączany jak każdy widżet).
- Oficjalny przykład: *Dodatek do paliwa* w [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources).

### Plany (przypomnienie z rotacją)
Przypomnienie może nieść **`plan`**: krótką rotację, która przesuwa się z **każdym tankowaniem**, które aplikacja zauważy (na przykład *czyste – dodatek 1 – czyste – dodatek 2*). Aplikacja pamięta pozycję i historię; strona pokazuje następne tankowanie, rotację, **Popraw plan** i historię z *dodano / nie dodano*.

```json
"reminders": [{
  "id": "additive", "title": "Fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "active_setting": "active", "range_setting": "range",
  "plan": [
    { "label": "Clean" },
    { "setting": "additive_1", "amount_setting": "amount_1", "label": "Additive 1" },
    { "label": "Clean" },
    { "setting": "additive_2", "amount_setting": "amount_2", "label": "Additive 2" }
  ]
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additive plan" }]
```

- Krok to stała **`label`** albo **`setting`** (nazwa, którą wpisał użytkownik) z opcjonalnym **`amount_setting`**; krok z `setting` to „dawka”, która może przypaść, krok tylko z etykietą to zwykłe tankowanie. Od 2 do 8 kroków; `l10n` tłumaczy etykiety.
- **`active_setting`** (przełącznik) włącza i wyłącza przypomnienie; **`range_setting`** (kilometry zasięgu) wstrzymuje je, dopóki zasięg samochodu nie spadnie poniżej tej wartości.
- Strona rodzaju **`plan`** nie potrzebuje pól; wskazuje przypomnienie przez `reminder`.

### Edytowalne plany (plan robi osoba)
Plan nie musi być ustalony przez pakiet. Z **`"plan": {"editable": true, ...}`** robi go osoba na stronie planu: **punkty tankowania** rundy, do czterech **rzeczy do dodania** (każda z nazwą i ilością w ml albo l), to, czy **przypomnienie** jest włączone, i **zasięg**, pod którym się pokazuje. Pakiet daje tylko ramę i wartości początkowe:

```json
"reminders": [{
  "id": "additive", "title": "Fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "plan": { "editable": true, "choices": 4, "steps": 12, "default": [0, 1, 0, 2], "range": 200, "label": "Clean", "l10n": { "de": { "label": "Sauber" } } }
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additive plan" }]
```

- **`choices`** (1 do 4): ile rzeczy do dodania osoba może zrobić. **`steps`** (2 do 24): ile tankowań może mieć jedna runda; po ostatnim plan zaczyna się od nowa. **`default`**: plan, od którego startuje (`0` = zwykłe tankowanie, `1`... = ta rzecz do dodania). **`range`**: zasięg w kilometrach, poniżej którego pokazuje się przypomnienie (50 do 2000; strona pokazuje go w jednostkach serwera). **`label`** / `l10n`: słowa dla zwykłego tankowania.
- Nie ma ustawień do zapisania: strona planu przechowuje to, co robi osoba (punkty tankowania, rzeczy do dodania, przypomnienie włączone / wyłączone, zasięg) w **stanie przypomnienia**, razem z pozycją i historią – więc jest częścią każdej kopii zapasowej samochodu. Plan, który pochodzi ze starej formy (nazwy i ilości w ustawieniach pakietu), przejmuje te wartości jeden raz.
- **Plan pyta.** Przy tankowaniu, przy którym trzeba było coś dodać, aplikacja pyta *czy dodano?* – na górze strony Paliwo, na stronie planu i w widżecie na Pulpicie. *Tak* oznacza linię historii jako dodaną (z czasem odpowiedzi) i przesuwa plan dalej. *Nie* zatrzymuje plan na tym przystanku: pyta ponownie przy następnym tankowaniu, tak często, jak trzeba, a przypomnienie przed nim wraca. Zwykłe tankowanie przesuwa plan samo. Przy wyłączonym przypomnieniu plan niczego nie pyta, niczego nie pokazuje i niczego nie mówi. Wybranie innego przystanku ręcznie (stuknięcie kafelka, z pytaniem wcześniej) zamyka otwarte pytanie jako niedodane; *Dodano teraz* zapisuje następny przystanek jako wykonany (dodany w domu, tankowanie, którego aplikacja nie zauważyła) i idzie dalej.
- **Historia** zachowuje dla każdej linii dzień tankowania, czas zapisania (i odpowiedzi) linii, przebieg i to, co było planowane – to, czego potrzebuje lista historii samochodu według dnia, tygodnia i miesiąca. Tankowanie datowane na więcej niż 45 dni przed początkiem planu (import starych tankowań) nie jest tankowaniem planu.
- **Widżet na Pulpicie** to osobny szeroki widżet (przesuwany jak każdy widżet, stojący pierwszy, dopóki nie zostanie przesunięty). Pokazuje się tylko wtedy, gdy ma coś do powiedzenia: pytanie *czy dodano?* (z *Tak* / *Nie* wprost w nim), następne tankowanie, gdy trzeba mieć gotowy dodatek, a zasięg jest poniżej granicy (albo nieznany), albo – zasięg niski, nic nie zaplanowano – *nic do dodania* (spokojnie, bez wyróżnienia). W przeciwnym razie czeka poza zasięgiem wzroku; gdy układ Pulpitu jest edytowany, jest miejscem w kreskach, żeby można go było przesunąć.
- **Powiadomienie** ma własny przełącznik w *Ustawienia → Użytkownik → Powiadomienia* (*Plan tankowania*, oferowany tylko dla samochodu, którego integracja ma plan robiony samodzielnie – zwykły przełącznik *Przypomnienia* go nie niesie): pytanie *czy dodano?* (powtarzane co kilka dni, dopóki nie padnie odpowiedź) i, **raz na każde tankowanie**, to, czego potrzebuje następne tankowanie, gdy zasięg spadnie poniżej wartości osoby. Zasięg ustawia się pod przełącznikiem, dla każdej osoby i samochodu, jak niski zbiornik; puste = zasięg planu, `0` = gdy tylko następny jest dodatek. Plan bez niczego do dodania niczego nie mówi.
- **Strona** otwiera się **pierścieniem** rundy (punkty zgodnie z ruchem wskazówek zegara od góry, następny duży) i obok niego kartą *Przed tankowaniem* (albo, po tankowaniu z dodatkiem, pytaniem *Po tankowaniu*), potem przystankami; **(i)** w nagłówku otwiera *Jak to działa* w krótkim oknie. Ma trzy okna – najpierw *Dodatki*, potem *Punkty tankowania*, potem *Przypomnienie* – każde z własnym *Edytuj* i własnym *Zapisz* / *Anuluj* (formularz wysyła `part` = `adds` / `stops` / `rem`, a serwer zmienia tylko tę część; bez `part` zapisywane jest wszystko).
- Wymaga Car Assistant 0.5.48 albo nowszego: starsze wersje ignorują edytowalny plan.

**Reguła:** integracja może nieść `service` tylko wtedy, gdy potrzebuje go dla własnej strony wewnątrz aplikacji (narzędzie w dodatku, `kind: "frame"` w [wtyczkach](plugins.pl.md)), nigdy do łączenia urządzenia ani samochodu – to zostaje wtyczką. Nie dostaje tokenu ani API wtyczek.

### Karta awaryjna (`emergency`, `checklist`)

Dwa kolejne rodzaje stron aplikacja rysuje sama z danych samochodu, jak plan przypomnienia: **`"kind": "emergency"`** (karta awaryjna z tablicą, numerem nadwozia, osobami, do których dzwonić, i numerami alarmowymi regionu, jako strona, obraz i PDF) oraz **`"kind": "checklist"`** (co robić po wypadku, przy awarii, przy pożarze i z baterią wysokiego napięcia). Żaden nie ma pól. Pakiet przynosi **dane**: klucz **`"emergency": {"regions": [...]}`** zawiera jeden obiekt na region (numery i listy kroków w tylu językach, w ilu napiszesz, `extends`, żeby budować na innym regionie – patrz [Regiony karty awaryjnej](emergency.pl.md)). Osoby, do których dzwonić, to wpisy strony twojego pakietu o identyfikatorze **`contacts`** (pola `role`: `person`, `breakdown`, `insurance`, `workshop` albo `other`; `name`; `phone`; `number`; `notes`), a wybory osoby to **ustawienia** `region`, `medical` i `note`. Przykładem jest oficjalny pakiet *Awaria i wypadek*. Klucz `emergency` jest ignorowany w pakiecie, który nie ma takiej strony.

### Wybory, które mówią językiem strony

Pole `select` strony – i ustawienie `select` – może dać każdej opcji jej słowa dla każdego języka: `{"value": "person", "label": "Contact person", "l10n": {"de": {"label": "Kontaktperson"}}}`. Wpis pokazuje słowa wyboru (w języku strony), a przechowywana jest jego `value`.

## Mapa

*Mapa* to wbudowana strona każdego samochodu (włącz ją w *Więcej -> Integracje*; dla nowego samochodu jest wyłączona). To jedna mapa na całym obszarze wewnątrz obszaru treści (na telefonie aż do krawędzi ekranu) z przyciskiem wstecz w lewym górnym rogu, przyciskami *Moja pozycja*, *Samochód* i *Mapa jasna / ciemna* w prawym górnym rogu i wyszukiwaniem pod nimi.

- **Domyślnie nic nie jest ładowane:** mapa potrzebuje *Ustawienia -> System -> Usługi online -> Mapa*, dopiero wtedy pokazuje OpenStreetMap przez tę aplikację (te same kafelki co widżet lokalizacji).
- **Samochód** jest rysowany na swojej ostatniej pozycji i porusza się, gdy strona jest otwarta. **Twoja własna pozycja** jest rysowana dopiero po naciśnięciu przycisku i zezwoleniu w przeglądarce (wymaga https); zostaje w twojej przeglądarce i nigdy nie jest wysyłana na serwer.
- **Wyszukiwanie:** wpisz miejsce albo adres i naciśnij szukaj (nigdy w trakcie pisania: publiczna usługa na to nie pozwala). Słowa trafiają do usługi Nominatim ustawionej w *System -> Informacje z mapy* (domyślnie publiczna usługa OpenStreetMap), razem z obszarem mapy. Gdy niczego nie daje, te same słowa można wyszukać w wybranej usłudze nawigacyjnej. Długie przytrzymanie na mapie stawia punkt.
- **Nawiguj:** wybrane miejsce albo samochód otwiera arkusz z listą *Nawiguj w:*. Pierwsze pozycje to **wtyczki samochodu, które oferują `navigate`** (patrz [Możliwości](plugins.pl.md#możliwości-capabilities-co-wtyczka-potrafi-zrobić-dla-aplikacji)); potem usługi nawigacyjne – Mapy Google, Mapy Apple, Waze, Bing Maps, OpenStreetMap, Mapy.com, HERE WeGo, Yandex Maps / Navigator, Magic Earth, Sygic i ogólny link geo dla Androida. Usługa to tylko **link** z celem w środku: telefon otwiera jej aplikację (albo stronę); nic nie jest do niej wysyłane z serwera. *Ustawienia -> Użytkownik -> Ustawienia osobiste -> Rozpocznij trasę w* to **twoja własna** aplikacja (przycisk *Rozpocznij trasę* przy stacjach, karta pozycji i mapa ją otwierają); *Ustawienia -> System -> Nawigacja* to ta dla wszystkich, którzy nie wybrali; *Automatycznie* oznacza wtyczkę samochodu, jeśli jest, w przeciwnym razie Mapy Google.
