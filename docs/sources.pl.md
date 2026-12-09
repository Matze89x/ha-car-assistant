# Źródła i pakiety

[🇬🇧 English](sources.md) · [🇩🇪 Deutsch](sources.de.md) · 🇵🇱 Polski

**Źródło** to miejsce, z którego oferowane są pakiety (integracje i wtyczki): repozytorium GitHub albo dowolny adres https, który serwuje te same pliki. Lista źródeł to **jedna lista dla całego serwera** (*Integracje / Wtyczki → Źródła*). *Dodaj* i *Zarządzaj* działają dla każdego pojazdu osobno. Chcesz zaoferować własny pakiet? [Udostępnij swoją wtyczkę](publish.pl.md) pokazuje to krok po kroku.

Nic nie jest samo pobierane ze źródła – tylko wtedy, gdy je dodasz, naciśniesz *Odśwież*, otworzysz pakiet, otworzysz okno aktualizacji pakietu (jego listę zmian), zainstalujesz go albo zaktualizujesz. Czytane są tylko opisy, **nic z pakietu nie jest wykonywane** – z wyjątkiem usługi wtyczki, którą sam zatwierdziłeś ([plugins.md](plugins.pl.md#wtyczki-z-usługą)). Taki pakiet to czytelny folder plus `package.zip`, a indeks podaje jego `sha256`.

## Reguła folderów

```
index.json                  (opcjonalny, zarezerwowany)
integrations/
  index.json                lista wszystkich integracji tego źródła
  <id>/plugin.json          jeden folder na integrację – nazwa folderu to id
plugins/
  index.json                lista wszystkich wtyczek tego źródła
  <id>/plugin.json          jeden folder na wtyczkę
```

Integracje i wtyczki rozdziela pierwszy folder. Źródło może oferować dowolną liczbę pakietów (indeks jest czytany do 200 wpisów).

### `index.json` (jeden na rodzaj)

```json
{
  "packages": [
    { "id": "example-plugin", "name": "Example plugin", "description": "Short text", "version": "1" }
  ]
}
```

- `id` – małe litery, cyfry, `-`, `_` (2–41 znaków); **musi być równe nazwie folderu**.
- `name`, `description`, `version` – pokazywane w *Dodaj*; wyższa `version` niż zainstalowana oferuje **Aktualizację**. `icon` (opcjonalna) – nazwa z zestawu ikon ([icons.md](icons.pl.md)): ikona kafelka, zanim cokolwiek zostanie zainstalowane. Podaj tę samą `icon` w `plugin.json` pakietu.
- Wersje są porównywane jako liczby (`1.10` jest nowsza niż `1.9`).
- **`min_app`** (opcjonalne, także w `plugin.json` pakietu, **ta sama wartość w obu**): najstarszy Car Assistant, na którym pakiet działa, jako liczba w rodzaju `"0.7.22"`. Podaj ją zawsze, gdy pakiet potrzebuje czegoś, co przyszło z pewną wersją Car Assistant (nowy klucz manifestu, nowy rodzaj strony) – wtedy starsza instalacja **ani nie oferuje aktualizacji, ani nie instaluje pakietu**: kafelek w *Dodaj* ma przyciemniony przycisk *Zainstaluj*, który po najechaniu myszą mówi *Wymaga Car Assistant 0.7.22 lub nowszego.*, aktualizacja nie trafia na listę, do powiadomienia ani do licznika, a nowy pakiet nie jest ogłaszany u dołu paska bocznego, dopóki sam Car Assistant nie zostanie zaktualizowany (wywołanie ręczne też jest odrzucane). Liczby są porównywane jako liczby, a dodatek deweloperski liczy dalej niż swoje wydanie (0.7.22.3 jest nowsza niż 0.7.22), więc pakiet na następne wydanie można tam wypróbować wcześniej. `tools/check_source.py` znajduje `min_app`, który różni się między indeksem a pakietem. Pakiet **bez** `min_app` działa na każdej wersji i jest oferowany oraz instalowany jak dawniej – pakiety napisane przez innych, zanim klucz istniał, działają bez zmian; niesie go tylko pakiet, który naprawdę potrzebuje czegoś nowszego (nasze tak).

### `plugin.json`

Opis jednego pakietu, patrz [plugins.md](plugins.pl.md) (id, name, version, description, author, homepage, settings). Rodzaj (integracja albo wtyczka) wynika z folderu; `id` musi być równe nazwie folderu.

## Rozwiązywanie problemów

- Pakiet się nie pokazuje: naciśnij *Lista aktualizacji* w *Dodaj* (nic nie jest samo czytane, chyba że włączysz codzienne sprawdzanie w *Ustawienia → System → Aktualizacje*). Jedno źródło to jedno repozytorium dla Integracji i Wtyczek jednocześnie; repozytorium może mieć `integrations/`, `plugins/` albo oba – brak folderu nie przeszkadza. `index.json` danego rodzaju musi wymieniać pakiet.
- Każdy pakiet mieszka w folderze nazwanym dokładnie jak jego `id` (`plugins/<id>/plugin.json`). Id używa tylko małych liter, cyfr, `-` i `_` (2–41 znaków); wszystko inne jest pomijane, a powód pokazany przy źródle.
- Prywatne repozytorium potrzebuje tokenu (dostęp do odczytu zawartości).
- Indeks może być `{"packages": [...]}` albo gołą listą. Główny `index.json` z `{"name": "..."}` nadaje źródłu nazwę.

## Przebieg

1. **Źródła** – dodaj adres repozytorium; prywatne repozytorium potrzebuje *klucza dostępu* (tokenu tylko do odczytu), który zostaje na serwerze.
2. **Dodaj** (dla każdego pojazdu) – pakiety wszystkich źródeł, stuknij jeden, żeby przeczytać jego opis, potem *Zainstaluj*.
3. **Zarządzaj** (dla każdego pojazdu) – ustawienia, *Sprawdź aktualizacje* (czyta źródła i oznacza kafelki, które mają nowszą wersję) i *Aktualizuj* na takim kafelku (otwiera [okno aktualizacji](#aktualizacja-pakietu)), *Uruchom / Zatrzymaj* (tylko wtyczki; integracje nie mają włącznika), *Odinstaluj*.

Pakiet, który został zainstalowany **bez źródła** (z pliku), pokazuje na kafelku *brak źródła* i jest oznaczony *Zainstalowane · bez źródła* w *Dodaj* – nie jest oferowany po raz drugi. Gdy źródło oferuje jego **nowszą** wersję, dostaje *Aktualizację* jak każdy inny i od tej chwili jest powiązany z tym źródłem (ustawienia, token i stan zostają). Gdy źródło oferuje **dokładnie tę samą** wersję, karta pokazuje jasny przycisk *Powiąż ze źródłem*: tylko wiąże pakiet z tym źródłem (jego następne aktualizacje będą stamtąd) – nic więcej się nie zmienia, nic nie jest pobierane. Źródło ze starszą wersją niczego nie zmienia.

**GitHub i jego limit.** Publiczne źródło GitHub jest czytane z `raw.githubusercontent.com`, które nie ma takiego limitu. **API** GitHub pozwala tylko na 60 anonimowych żądań na godzinę z jednego adresu internetowego – dla wszystkich za tym adresem – i jest używane dla źródła z kluczem dostępu (klucz podnosi limit do 5000) oraz przez inne dodatki i narzędzia w twojej sieci. Car Assistant przechowuje każdy przeczytany plik razem z ETag nazwanym przez serwer: ponowne pytanie nic nie kosztuje (serwer odpowiada „niezmieniony”), plik przeczytany w ciągu ostatnich dziesięciu minut nie jest pytany ponownie, a gdy limit zostanie osiągnięty albo połączenie zniknie, lista pokazuje to, co było znane wcześniej, i mówi o tym (*źródło nie odpowiedziało ... lista jest taka, jaka była znana wcześniej*) – problemem nie jest klucz dostępu; spróbuj później.

Źródło można usunąć tylko wtedy, gdy nie został **żaden zainstalowany z niego pakiet**.

## Aktualizacja pakietu

Kafelek, którego źródło oferuje nowszą wersję, mówi **Dostępna aktualizacja: v1.2.0**. Stuknij tę linię – albo przycisk *Aktualizuj* – a otworzy się okno, jak przy aktualizacji Home Assistant:

<img src="screenshots/en/update-window.png" alt="Okno aktualizacji pakietu" width="320">

- **zainstalowana** i **dostępna** wersja oraz źródło, z którego pochodzi aktualizacja,
- **Co nowego**: lista zmian pakietu, przewijana wewnątrz okna,
- *Anuluj* i *Aktualizuj teraz*. Nic nie jest aktualizowane przed *Aktualizuj teraz* i nic samo z siebie.

Lista zmian jest czytana, **gdy okno się otwiera** (jeden mały plik tekstowy, przechowywany przez dziesięć minut jak każdy plik źródła) – nigdy wcześniej i nigdy w tle. Pakiet bez listy zmian mówi *Dla tego pakietu nie ma listy zmian.* Lista zmian, która nie ma wpisu dla nowej wersji, mówi o tym, a gdy źródła nie da się dosięgnąć, okno mówi, że listy zmian nie dało się wczytać – aktualizacja nadal jest możliwa. Pakiet z usługą mówi, że zatwierdzenie, które dałeś przy instalacji, przechodzi na nową wersję; pakiet, który wciąż czeka na pierwsze zatwierdzenie, jest najpierw sprawdzany (*Sprawdź i zatwierdź*) i nie ma okna aktualizacji. Okno jest takie samo na stronie Integracji i Wtyczek.

**Podczas aktualizacji.** *Aktualizuj teraz* nie opuszcza strony: przyciski ustępują miejsca **paskowi**, który mówi, jak daleko jest aktualizacja, z krokiem, w którym jest – *Odczytuję nową wersję*, *Pobieram pakiet* (z megabajtami, które już przyszły, dla pakietu z plikami albo programem), *Sprawdzam i rozpakowuję pliki*, *Zapisuję*, *Uruchamiam nową wersję* – a potem strona jest wczytywana ponownie, z komunikatem. Pasek pokazuje to, co aktualizacja naprawdę robi, nie zegar: nigdy nie cofa się i osiąga 100 % dopiero wtedy, gdy aktualizacja jest gotowa. Okna nie można zamknąć, dopóki pracuje. Gdy aktualizacja się nie powiedzie, pasek zatrzymuje się tam, gdzie był, i robi się czerwony, a strona mówi dlaczego. Zapytać o postęp mogą tylko osoby, które mogą aktualizować.

## Lista zmian pakietu

Umieść `CHANGELOG.md` obok `plugin.json` pakietu; okno aktualizacji go pokazuje.

```
plugins/my-plugin/
  plugin.json
  CHANGELOG.md          tekst (także dla każdego języka, który nie ma własnego pliku)
  CHANGELOG.de.md       opcjonalnie: jeden plik na język, CHANGELOG.<code>.md – ten w języku strony jest pierwszy
```

Pisz w sekcjach dla każdej wersji, najnowsza pierwsza:

```markdown
## 1.2.0 - 2026-11-27
### Added
- A forecast for the next **three days** on the tile
### Fixed
- The tile showed the wrong day around midnight

## 1.1.0 - 2026-10-30
- Wind speed on the tile
```

- Okno pokazuje tylko to, **co jest nowe dla osoby**: sekcje nowsze niż zainstalowana wersja (liczby są porównywane jako liczby: `1.10` jest nowsza niż `1.9`). Nagłówek nazywa swoją wersję pierwszą liczbą – `1.2.0`, `v1.2`, `[1.2.0] - 2026-11-27`, `Version 1.2` –; sekcja bez wersji (*Unreleased*) nie jest pokazywana. Tekst, który nie jest w sekcjach dla każdej wersji, jest pokazywany w całości.
- To **tekst**: nagłówki, listy, akapity, `kod`, **pogrubienie** i *kursywa*. Link albo obraz pokazuje tylko swoje słowa, a HTML jest pokazywany jako tekst, więc nic się nie uruchamia: lista zmian pochodzi ze źródła – cudzego miejsca – i nie może wnieść na stronę ani linku, ani kodu. Bardzo długie teksty są obcinane (około 24 000 znaków).
- Plik jest czytany jak każdy inny plik źródła (publiczne repozytorium GitHub: `raw.githubusercontent.com`, bez limitu). Kopia standardowego źródła, która przychodzi z aplikacją, niesie także listy zmian; plik, którego kopia nie ma, jest czytany ze źródła, gdy okno się otwiera.
- `python tools/check_plugin.py` i `python tools/check_source.py` dają wskazówki (nie błędy), gdy pakiet nie ma listy zmian, ma tylko plik jednego języka, nie ma sekcji dla każdej wersji albo nie ma sekcji dla swojej bieżącej wersji.
- Pakiet bez listy zmian (starszy) po prostu mówi o tym w oknie – nic się nie psuje.

## Utrzymywanie źródła na bieżąco

Twoje własne wtyczki i integracje należą do **źródła** tylko dla nich – jednego repozytorium z folderem na pakiet – a **nie** do forka aplikacji: fork, który niesie twoje pakiety, z każdym wydaniem oddala się od aplikacji i trzeba go ręcznie dociągać. Źródło pozostaje niezależne od aplikacji, a aplikacja ma je w polu widzenia:

- `python tools/check_source.py <folder źródła>` czyta każdy pakiet tak, jak czyta go **ta** wersja aplikacji (to samo sprawdzenie co `tools/check_plugin.py`), porównuje indeksy z folderami (identyfikatory, wersje, sumy kontrolne) i patrzy na pliki pojazdów. Błędy kończą się kodem wyjścia 1, wskazówki (literówka w kluczu, brakująca ikona albo tłumaczenie) są tylko wypisywane.
- Wielokrotnego użytku workflow `.github/workflows/check-source.yml` z repozytorium aplikacji uruchamia je na źródle. Skopiuj [`docs/examples/source-ci.yml`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml) do `.github/workflows/check.yml` swojego źródła: przy każdej zmianie **i w każdy poniedziałek** całe źródło jest sprawdzane z najnowszą aplikacją, więc dowiadujesz się o pakiecie, który już nie pasuje, bez potrzeby zaglądania. Sprawdzenie mieszka w aplikacji, więc jest zawsze tak nowe jak aplikacja; prywatne źródło też może z niego korzystać. Żeby sprawdzać z ustaloną wersją, dodaj `with: {app-ref: v0.5.24}`.
- Jedno źródło dla wszystkiego, co do siebie należy (publiczne dla pakietów, z których może korzystać każdy, **prywatne** dla osobistych wtyczek i wtyczek do konkretnych samochodów – nigdy publiczne), jeden folder na pakiet. Pakiet, który wyrasta na własny projekt (własna historia, wydania i narzędzia pomocnicze), może przenieść się do własnego repozytorium; źródło tylko go wtedy wymienia.

## Ustawienie fabryczne

Po świeżym starcie pierwszym źródłem jest repozytorium pakietów projektu, [ha-car-assistant-sources](https://github.com/Matze89x/ha-car-assistant-sources) – zawiera też instrukcje pisania własnych pakietów. Można je usunąć (gdy nic z niego nie jest zainstalowane) i przywrócić przez *Przywróć domyślne źródło*.

### Standardowe źródło przychodzi z aplikacją

Kopia standardowego źródła – jego pakiety i trzy samochody demo (spalinowy, elektryczny, hybryda plug-in) – przychodzi **z każdą wersją aplikacji** (`carassistant/app/carassistant/stdsource/`, tworzona przez `tools/sync_stdsource.py`, tak samo w dodatku deweloperskim i w wydaniu). Dopóki nie naciśniesz na nim *Lista aktualizacji*, lista i pakiety są czytane stamtąd: świeży start i *Po prostu zajrzyj* nie potrzebują połączenia ani limitu. *Lista aktualizacji* pyta GitHub (niezmieniony plik nic nie kosztuje); to, co znajdzie, jest używane od tej chwili. Nowsza wersja aplikacji przynosi nowszą kopię, a jej lista pokazuje tę kopię ponownie, dopóki jej nie zaktualizujesz. Jeśli aktualizacja się nie powiedzie (limit, brak sieci), lista zostaje taka, jaka była, a źródło o tym mówi. **Wprowadzenie przy pierwszym starcie** pokazuje swoje dodatki z tej kopii (żeby zajrzeć, nie trzeba połączenia); gdy osoba włączy jeden i kontynuuje, źródło JEST pytane raz – lista i pakiet są czytane świeżo z repozytorium – a bez połączenia odpowiada kopia aplikacji, więc wprowadzenie nigdy się nie zatrzymuje.
