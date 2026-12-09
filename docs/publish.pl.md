# Udostępnij swoją wtyczkę

[🇬🇧 English](publish.md) · [🇩🇪 Deutsch](publish.de.md) · 🇵🇱 Polski

Zrobiłeś wtyczkę albo integrację i mogą z niej korzystać także inni – dla tego samego samochodu, tej samej ładowarki, tej samej usługi internetowej. Ta strona pokazuje, jak ją wydać, żeby każdy mógł ją zainstalować z Car Assistant, i jak utrzymywać ją na bieżąco. Potrzebujesz darmowego konta GitHub; nie musisz znać gita.

> **W skrócie:** umieść pakiet we **własnym źródle** – repozytorium GitHub –, sprawdź go przez `tools/check_source.py` i podaj ludziom adres. Nic nie wymaga naszej zgody, a działa z każdym Car Assistant. Układ źródła jest w [Źródła i pakiety](sources.pl.md); jak napisać pakiet, jest w [Zacznij tutaj](start-here.pl.md) i w [Napisz wtyczkę z asystentem AI](plugin-ai.pl.md).

## Trzy sposoby wydania pakietu

| Sposób | Dobre dla | Czego potrzebują inni |
|---|---|---|
| **Publiczne źródło** na GitHub | wszystkich; aktualizacje, lista zmian, wtyczki z usługą | adresu twojego repozytorium |
| **Prywatne źródło** | rodziny, przyjaciół, twoich własnych samochodów | adresu i *klucza dostępu* tylko do odczytu od ciebie |
| **Pojedynczy plik** | wtyczki bez usługi albo integracji, jednorazowo | pliku: *Dodaj → Prześlij* |

Wtyczka **z usługą** (własnym programem) może pochodzić tylko ze źródła: aplikacja sprawdza jej sumę kontrolną z listą źródła, a administrator musi ją przeczytać i zatwierdzić ([dlaczego](plugins.pl.md#wtyczki-z-usługą)).

## Zanim ją udostępnisz

1. Działa: wypróbowałeś ją przez `tools/plugin_dev.py` ([Zacznij tutaj](start-here.pl.md)) – a wtyczka, która zapisuje jazdy, zrobiła przejazdy, na które patrzyłeś ([jazdy i zapłon](plugin-ai.pl.md#jazdy-i-zapłon)).
2. `python tools/check_plugin.py <folder>` niczego nie znajduje.
3. **W folderze nie ma niczego prywatnego:** żadnego hasła, tokenu ani klucza, żadnego VIN, żadnej pozycji własnego samochodu, żadnego adresu. Osoba, która instaluje wtyczkę, wpisuje własny login na jej stronie ustawień.
4. `plugin.json` mówi jednym zdaniem, co robi pakiet (`description`), kto go zrobił (`author`), gdzie cię znaleźć (`homepage`: adres twojego repozytorium) i jaką ma `icon` ([ikony](icons.pl.md)). Niemieckie teksty kafelka trafiają do `l10n`.

## Zrób źródło na GitHub

**1. Repozytorium.** Na github.com: *New repository*, nazwa (na przykład `my-car-assistant-source`), **Public**, zaznacz *Add a README file*.

**2. Folder twojego źródła.** W kopii tego repozytorium ([czego potrzebujesz](start-here.pl.md#czego-potrzebujesz)) `tools/new_plugin.py` układa pakiet i zapisuje jego linię na liście źródła:

```
python tools/new_plugin.py my-plugin --out my-source
```

Pakiet, który już masz, trafia w to samo miejsce: `my-source/plugins/<id>/plugin.json` – folder nazywa się jak `id` – i linia w `my-source/plugins/index.json`. Integracja trafia tak samo pod `integrations/` ([reguła folderów](sources.pl.md#reguła-folderów)).

**3. Wtyczka z usługą** jest wydawana jako zip. To buduje `package.zip` (za każdym razem tak samo) i zapisuje jego sumę kontrolną na liście:

```
python tools/build_plugin_package.py my-source my-plugin
```

**4. Sprawdź całe źródło,** tak jak czyta je aplikacja. Musi skończyć się bez błędu:

```
python tools/check_source.py my-source
```

**5. Umieść pliki w repozytorium.** Dla małego źródła wystarczy przeglądarka: otwórz repozytorium, *Add file → Upload files*, przeciągnij tam foldery `plugins` (i `integrations`) z `my-source`, *Commit changes*. Z gitem:

```
git clone https://github.com/<you>/<repository>.git
```

Skopiuj foldery z `my-source` do klonu, potem:

```
cd <repository>
git add .
git commit -m "My plugin 1.0"
git push
```

**6. Spójrz na to tak, jak robi to aplikacja.** Otwórz w przeglądarce `https://raw.githubusercontent.com/<you>/<repository>/HEAD/plugins/index.json`. Musi pokazać twoją listę: aplikacja czyta dokładnie te adresy, z **domyślnej gałęzi** repozytorium. `404` oznacza, że pliku nie ma na tej gałęzi, repozytorium jest prywatne albo folder jest źle nazwany.

## Podaj ludziom adres

Adres źródła to adres repozytorium, z niczym po jego nazwie – bez gałęzi, bez folderu: `https://github.com/<you>/<repository>`. W Car Assistant otwórz *Wtyczki*, potem *Dodaj*: kafelek **Dodaj źródło** go przyjmuje; potem **Lista aktualizacji**, stuknij wtyczkę i *Zainstaluj*. Wtyczka z usługą czeka na zatwierdzenie administratora (*Zarządzaj → Sprawdź i zatwierdź*). Inne adresy `https`, które serwują te same pliki, też działają (na przykład GitHub Pages), o ile są publiczne.

Wystarczy wpis na forum:

> Źródło dla samochodu Example: `https://github.com/you/my-car-assistant-source` – w Car Assistant: *Wtyczki → Dodaj → Dodaj źródło*.

To, co wypchniesz, pokaże się po kilku minutach: plik, który aplikacja czytała w ciągu ostatnich dziesięciu minut, nie jest pytany ponownie, a GitHub też przez chwilę trzyma pliki.

## Co należy do repozytorium oprócz pakietu

- **README** dla ludzi, którzy znajdą repozytorium: co robi każdy pakiet i dla jakiego samochodu albo usługi, co wysyła do Car Assistant i co czyta, z jakimi adresami łączy się usługa (te same co `connects` w jej `plugin.json`), jak ją skonfigurować i kogo pytać. Powiedz wprost, że nie jest zrobiona ani zatwierdzona przez producenta.
- **Plik licencji** – wybierz ją świadomie (GitHub oferuje listę, gdy dodajesz plik). Biblioteka pomocnicza `carassistant_sdk.py`, którą `tools/new_plugin.py` kopiuje do usługi, pochodzi z tego repozytorium i podlega jego licencji, GPL-3.0 ([LICENSE](https://github.com/Matze89x/ha-car-assistant/blob/main/LICENSE)).
- **`CHANGELOG.md`** obok każdego `plugin.json`: okno aktualizacji go pokazuje ([jak](sources.pl.md#lista-zmian-pakietu)).

## Aktualizacje

1. Podnieś `version` w `plugin.json` **i** na liście `index.json` – wyższa liczba niż zainstalowana oferuje *Aktualizację*; liczby są porównywane jako liczby (`1.10` jest nowsza niż `1.9`).
2. Dodaj sekcję `## 1.2.0 - 2026-12-04` do `CHANGELOG.md`: ludzie czytają ją w oknie aktualizacji, zanim naciśną *Aktualizuj teraz*.
3. Wtyczka z usługą: zbuduj `package.zip` ponownie, żeby jego suma kontrolna na liście była nowa.
4. `python tools/check_source.py my-source`, zatwierdź, wypchnij.

Ludzie naciskają *Sprawdź aktualizacje*; nic nie aktualizuje się samo. Zachowaj `key` ustawienia, gdy zmieniasz pakiet: wartość, którą wpisała osoba, jest przechowywana pod nim.

## Prywatne źródło

Użyj prywatnego repozytorium dla rodziny, przyjaciół albo własnych samochodów. Prywatne repozytorium jest czytane przez interfejs GitHub, który potrzebuje **klucza dostępu** – tokenu tylko do odczytu, który zostaje na serwerze osoby dodającej źródło:

1. Na GitHub: *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token* (GitHub od czasu do czasu przenosi te menu).
2. **Repository access:** *Only select repositories* – twoje źródło. **Permissions:** *Contents: Read-only*. Ustaw datę wygaśnięcia.
3. Daj klucz osobie, której ufasz. W Car Assistant dodaje ona źródło i wpisuje klucz w pole *Klucz dostępu*; nigdy więcej nie jest pokazywany.
4. Żeby odebrać dostęp, usuń klucz na GitHub.

Traktuj klucz jak hasło: otwiera całe repozytorium do odczytu.

## Pojedynczy plik

Dla wtyczki **bez usługi** albo integracji wystarczy sam plik: wyślij `plugin.json` (albo `.zip`, który trzyma go w katalogu głównym, najwyżej 100 kB). Osoba instaluje go przez *Wtyczki → Dodaj → Prześlij*. Za takim pakietem nie ma źródła: żadnej listy aktualizacji, żadnej listy zmian, nowa wersja jest instalowana jako nowy plik.

## Utrzymuj źródło w dobrym stanie

Źródło pozostaje niezależne od aplikacji – **nie** jest jej forkiem, który z każdym wydaniem by się oddalał ([dlaczego](sources.pl.md#utrzymywanie-źródła-na-bieżąco)). Skopiuj [`docs/examples/source-ci.yml`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml) do `.github/workflows/check.yml` swojego repozytorium: przy każdej zmianie i w każdy poniedziałek całe źródło jest sprawdzane z najnowszym Car Assistant, więc dowiadujesz się o pakiecie, który już nie pasuje, bez potrzeby zaglądania.

## Czego ludzie od ciebie oczekują

Ludzie instalują twój pakiet na swoim serwerze, a usługa działa wewnątrz ich dodatku. Zasłuż na to zaufanie:

- **Utrzymuj usługę małą i czytelną.** Administrator czyta ją przed zatwierdzeniem. Pliki usługi muszą być czytelnym tekstem; aplikacja odrzuca tam programy (pliki binarne).
- **Powiedz, do czego sięgasz.** Wymień każdy adres w `connects` i w README.
- **Aktualizacja zachowuje zatwierdzenie.** Gdy administrator naciska *Aktualizuj*, zatwierdzenie dane przy instalacji przechodzi na nową wersję. Więc nigdy nie dodawaj w aktualizacji tego, czego nie mówiła wcześniejsza wersja; nazwij nowy adres albo nowy pakiet Pythona w liście zmian.
- **Żadnych sekretów w repozytorium.** Historia repozytorium jest publiczna: token, który raz był w pliku, pozostaje czytelny nawet po usunięciu pliku – unieważnij go od razu.
- **Sprawdź warunki korzystania dostawcy,** z którego usługą rozmawia twoja wtyczka. Niektórzy zabraniają dostępu inaczej niż przez ich własną aplikację.
- **Nie udawaj oficjalnej.** Nazwij pakiet tym, co robi („Połączenie z samochodem Example”), nie używaj logo producenta i powiedz, że nie jest z nim powiązany.
- **Powiedz, kiedy kończysz.** Linia w README, że wtyczka nie jest już utrzymywana, pomaga wszystkim.

## Bądź znaleziony

Podaj ludziom adres (forum, grupa właścicieli tego samego samochodu). Na GitHub dodaj do repozytorium temat **car-assistant-source** (koło zębate obok *About*): każdy może wtedy znaleźć źródła innych pod `github.com/topics/car-assistant-source`.

**Standardowe źródło.** [ha-car-assistant-sources](https://github.com/Matze89x/ha-car-assistant-sources) przychodzi z każdym Car Assistant i ma zaufanie od pierwszego startu, więc zawiera tylko to, czym zajmuje się sam projekt: demo, wtyczkę Home Assistant i kilka ogólnych pakietów. Pakiety innych nie są w tej chwili do niego przyjmowane, a pakiet dla jednego konkretnego samochodu albo urządzenia tam nie należy – ta sama zasada co dla samej aplikacji ([Contributing](https://github.com/Matze89x/ha-car-assistant/blob/main/CONTRIBUTING.md)). Jeśli uważasz, że twój jest przydatny dla każdego – ogólny, bez marki, bez prywatnych danych – zacznij *Discussion* w [repozytorium projektu](https://github.com/Matze89x/ha-car-assistant) i powiedz dlaczego. To, czy i jak pakiety innych są przejmowane, decydują opiekunowie; nie ma jeszcze stałej procedury.
