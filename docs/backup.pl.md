# Kopie zapasowe

[🇬🇧 English](backup.md) · [🇩🇪 Deutsch](backup.de.md) · 🇵🇱 Polski

Car Assistant ma dwie osobne kopie zapasowe. Każdą można wykonać i przywrócić niezależnie.

## Sekrety i hasło

Plik kopii zapasowej jest po to, żeby go nosić – do innego systemu, do folderu w chmurze, do znajomego – więc **bez hasła nie zawiera żadnego sekretu**: żadnego zachowanego tokenu połączenia, żadnego hasła wtyczki, żadnego klucza dostępu do źródła, żadnego kodu dostępu strony integracji.

Z **hasłem** (co najmniej 8 znaków, wybranym przy tworzeniu kopii, nigdy niezapisywanym) wszystkie one wędrują w jednym bloku pliku, `secrets.enc`. Blok jest zaszyfrowany kluczem wyprowadzonym z hasła (scrypt ze świeżą losową solą) i uwierzytelniony: błędne hasło albo zmieniony blok zostaje rozpoznany, a nikt nie przeczyta go bez hasła. Hasło wpisuje się w formularzu – nigdy nie jest częścią adresu, dziennika ani pliku.

- Plik z sekretami pyta o swoje hasło przy przywracaniu. Błędne zatrzymuje przed ruszeniem czegokolwiek. *Przywróć bez sekretów* przywraca wszystko inne, a tokeny, hasła, klucze i kody zostawia puste.
- Zgubione hasło traci tylko sekrety (skonfiguruj wtyczki od nowa, wpisz hasła jeszcze raz); dane i tak są w pliku.
- Kopia bezpieczeństwa, którą Car Assistant robi, zanim zastąpi auto albo cały system, zostaje w tym systemie i trzyma sekrety zapieczętowane kluczem tego systemu, więc cofnięcie przywracania tam nie wymaga hasła.

## 1. Kopia pojazdu (jedno auto)

Format pliku opisuje [vehicle-file.md](vehicle-file.pl.md) – to także sposób na import auta z innego programu.

*Ustawienia → Samochód → Kopia zapasowa i zarządzanie* pobiera jeden plik zip ze wszystkim, co należy **tylko do tego auta**:

- pojazd i wszystkie jego listy (serwis, tankowania i ładowanie, **sesje ładowania**, przejazdy z trasą i podsumowaniami, terminy, zadania, opony, modyfikacje, części, liczniki, **pliki** ze strony [Pliki](files.pl.md) z ich folderami, zdjęcia i filmy – przełącznik *Dołącz pliki* pomija pliki, żeby kopia była mała), jego bieżące wartości oraz zdarzenia, pozycje i sygnały zgłoszone przez jego wtyczki
- **instrukcja obsługi** ze zdjęciami stron, gdy została zaimportowana jako pakiet (patrz [manual-package.md](manual-package.pl.md); zdjęcia dodają swój rozmiar do pliku, do limitu 500 MB)
- **każde ustawienie tego auta** (nawigacja, widżety na Pulpicie, ukryte funkcje, cena prądu w domu, ...)
- jego **tokeny połączenia** (odcisk, który trzyma serwer, więc wtyczka działa dalej z tokenem, który już ma); z hasłem także sam zachowany token, żeby przewodnik konfiguracji mógł go zaoferować ponownie
- jego **integracje i wtyczki** z ustawieniami i wpisami, **skąd każda pochodziła** (jej źródło, wersja i suma kontrolna) oraz czy działała – ale **nie same pakiety**; z hasłem także hasła wtyczek, klucze dostępu do ich źródeł i kody dostępu stron integracji

*Dodaj pojazd → Przywróć pojazd z kopii zapasowej* tworzy **nowy** pojazd z takiego pliku (ta sama nazwa dostaje numer); auto, które już tu jest, zostaje zastąpione albo skopiowane – jak zdecydujesz. Gdy auto miało pakiety, których ten system jeszcze nie ma, strona wymienia je wraz ze źródłami i pyta – **Pobierz i skonfiguruj pakiety** jest domyślnie włączone, a twoje kliknięcie *Przywróć* jest zgodą:

- brakujące źródła są dodawane (prywatne źródło z kluczem dostępu z bloku hasła) i odczytywane; każdy pakiet jest instalowany ze swojego źródła – pakiet z usługą lub plikami tylko wtedy, gdy suma kontrolna tego, co oferuje źródło, zgadza się z tym, co mówi jego indeks, jak zawsze;
- to, co działało, jest włączane ponownie, z ustawieniami i tokenem;
- usługa (albo pliki, które pakiet wydaje) jest **zatwierdzana ponownie tylko wtedy, gdy pakiet jest bajt w bajt tym, który zatwierdziłeś wcześniej** – ta sama suma kontrolna, ten sam opis – a kopia mówi to w swoim bloku hasła; plik bez tego albo pakiet, który się od tamtej pory zmienił, czeka na twoje zatwierdzenie na własnej stronie, jak zawsze;
- źródło, które nie odpowiada, albo pakiet, którego już nie oferuje, zostawia ten pakiet jako *potrzebuje pakietu* (jego ustawienia i token zostają), a strona to mówi. Przy wyłączonym przełączniku wszystko startuje **wyłączone**, a brakujący pakiet jest wymieniony w Wtyczkach / Integracjach (przycisk *Zainstaluj*, gdy źródło go oferuje, w przeciwnym razie adres do dodania w *Źródłach*);
- token, który ten system już zna (kopia obok oryginału), nie jest duplikowany: skonfiguruj wtyczkę od nowa, żeby dostać nowy.

## 2. Kopia systemu (wszystko)

*Ustawienia → System → Kopia zapasowa* to cała baza danych plus wszystkie pliki: każdy pojazd, **użytkownicy** i ustawienia. Z hasłem sekrety bazy – zachowane tokeny, hasła wtyczek, klucze dostępu do źródeł, kody dostępu i klucz push – opuszczają kopię i wędrują w zaszyfrowanym bloku, więc przywrócenie w **innym systemie** je zwraca (zapieczętowane kluczem tamtego systemu). Bez hasła zostają zapieczętowane kluczem tego systemu i nigdzie indziej na nic się nie przydadzą. Skróty haseł wszystkich użytkowników są w pliku tak czy inaczej: trzymaj go bezpiecznie. Przywracanie zastępuje wszystko (kopia bezpieczeństwa bieżącego stanu zostaje). **Pliki zainstalowanych pakietów** (kod usługi, pliki, które wydaje) nie są w kopii – są pobierane ponownie ze swoich źródeł zaraz po przywróceniu, ale tylko wtedy, gdy są dokładnie tym pakietem, który był zainstalowany; pakiet, który zmienił się u źródła, to aktualizacja, którą naciskasz sam, a pakiet, którego źródło nie odpowiada, pokazuje na swojej stronie zatwierdzenia *Pobierz pliki ponownie*.

### Kopia sprzed aktualizacji

Gdy aktualizacja zmienia bazę danych (nowa wersja Car Assistant przynosi nowy schemat), Car Assistant najpierw zachowuje obok **całą kopię bazy, jaka była** – dwie ostatnie są przechowywane. Migracja jest stosowana w całości albo wcale, ale migracja, która przechodzi i mimo to robi coś źle, nie może zostać cofnięta od środka; kopia jest tym, od czego aktualizacja wystartowała. Najnowsza jest oferowana w *Ustawienia → System → Kopia i przywracanie → Kopia sprzed ostatniej aktualizacji* (plik taki, jaki był, sekrety zapieczętowane kluczem tego systemu, więc trzymaj go tak bezpiecznie jak kopię zapasową). Nowa baza albo aktualizacja bez zmiany bazy nie robi kopii. Jeśli na dysku nie ma na nią miejsca, aktualizacja idzie dalej bez niej (dziennik o tym mówi).

## Duże pliki przez Home Assistant

Kopia, instrukcja obsługi albo film może być większa niż 16 MiB – kopia systemu auta z wieloma zdjęciami, dokumentami i filmami z łatwością dochodzi do 300 MB. Własne drzwi Home Assistant dla dodatków (*ingress*, panel na pasku bocznym) wczytują przesyłany plik najpierw do pamięci i **odrzucają treść większą niż 16 MiB** (*Maximum request body size 16777216 exceeded*) – zanim żądanie w ogóle dotrze do Car Assistant. Dodatek prosi więc Supervisora, żeby **strumieniował** to, co jest wysyłane (`ingress_stream: true` w jego `config.yaml`): przesyłanie przychodzi wtedy kawałkami, nigdy jako jeden blok, a limit Home Assistant już nie obowiązuje. Dotyczy to wersji, która zawiera tę linię (najpierw dodatek Developer); **zaktualizuj dodatek** (nie tylko go uruchom ponownie), żeby Home Assistant wczytał nową linię.

Kopia jest budowana na dysku i stamtąd wysyłana – nigdy w całości w pamięci roboczej, więc duża nie obciąża małego komputera. To, co już jest spakowane (zdjęcia, filmy, PDF, zipy), jest tylko zapisywane. **Kopia systemu większa niż 500 MB** (tyle, ile może przeczytać przywracanie) jest odrzucana z podpowiedzią: kopia Home Assistant obejmuje cały folder danych, razem z plikami strony *Pliki*.

- Car Assistant ma własne limity, liczone w trakcie nadchodzenia treści (strumieniowana treść nie ma `Content-Length`): kopia do **500 MB**, instrukcja obsługi do 60 MB, film lub zdjęcie do 40 MB, dokument do 25 MB; formularz albo wywołanie wtyczki jest z natury małe (najwyżej 8 MiB).
- Ze starszym dodatkiem albo gdy przywracanie nadal jest odrzucane: otwórz Car Assistant przez **port**, który mapujesz w ustawieniach *Sieć* dodatku (`http://<twój adres>:<port>`, z kontem – patrz [Instalacja](install.pl.md)); ta droga nie przechodzi przez ingress i nie ma limitu 16 MiB.
- Żeby przenieść **wszystko** do innego Home Assistant, najprościej użyć kopii zapasowej Home Assistant: dodatek jest w niej zawarty (na zimno), razem z danymi.
- Pamięć: przywracanie wczytuje plik do pamięci jeden raz – zaplanuj rozmiar pliku jako wolną pamięć na czas jego działania.

## Zgodność

Każda kopia ma numer `format` (teraz **3**; kopia systemu także numer `schema` swojej bazy). **Nowszy Car Assistant przywraca każdy starszy format** – od teraz, nie dopiero od 1.0:

- *złote pliki* z [`tests/fixtures/backups/`](https://github.com/Matze89x/ha-car-assistant/blob/main/tests/fixtures/backups/README.md) – jedna kopia każdego formatu, jaki kiedykolwiek istniał, zrobiona kodem tego formatu i nigdy niezmieniana – są przywracane przez zestaw testów przy każdej zmianie; nowy format przynosi najpierw swój złoty plik, inaczej testy się nie powiodą;
- starsza baza jest doprowadzana do aktualności migracjami; czytnik ignoruje kolumny, których nie zna, a brakujące wypełnia wartością domyślną, więc drobne zmiany nigdy nie psują starego pliku;
- kopia z **nowszej** aplikacji jest odrzucana z podpowiedzią, żeby zaktualizować;
- nic z auta nie może zostać zapomniane, gdy aplikacja rośnie: każda tabela bazy albo jest częścią kopii pojazdu, albo jest wymieniona w `vehiclebackup.py` jako pominięta, z powodem (dzienniki i widoki ruchu wtyczek, ludzie i urządzenia całego systemu) – test nie przechodzi dla nowej tabeli, której nie ma na żadnej z list – i tak samo każde ustawienie, które kod trzyma osobno dla auta.

Co się zmieniło: **format 3** (0.7.3) – pliki strony [Pliki](files.pl.md): tabele `file_folders` i `file_items`, ich bajty jako `files/explorer/<id>` oraz `with_files` (false, gdy ktoś pominął pliki); pliki starej strony *Dokumenty* w kopii starszego formatu wracają jako pliki folderu *Dokumenty*; **format 2** (0.5.37) – sesje ładowania, podsumowania przejazdów, zdarzenia, pozycje i sygnały auta, każde ustawienie auta (brakowało ceny prądu w domu), skąd pochodził każdy pakiet oraz blok sekretów; **format 1** – pierwszy.

Auta demo z [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources) to kopie pojazdów zrobione w ten sposób (`tools/make_demo_vehicles.py`); żeby odświeżyć jedno, przywróć je, popraw i pobierz jego kopię jeszcze raz.
