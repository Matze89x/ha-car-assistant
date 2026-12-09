# Zacznij tutaj – twoja pierwsza integracja albo wtyczka

[🇬🇧 English](start-here.md) · [🇩🇪 Deutsch](start-here.de.md) · 🇵🇱 Polski

Nie musisz wiedzieć, jak Car Assistant działa w środku. Ta strona prowadzi cię od zera do pakietu, który działa w **prawdziwym Car Assistant na twoim komputerze** – w około dziesięć minut – a potem do *źródła*, które mogą dodać inni ludzie. Pozostałe strony zawierają szczegóły; ta mówi, które przeczytać i kiedy. Wtyczkę może napisać za ciebie asystent AI: [Napisz wtyczkę z asystentem AI](plugin-ai.pl.md).

## 1. Co chcesz zbudować?

| Chcę ... | Zbuduj ... | Kod? | Idź do |
|---|---|---|---|
| własne listy, notatki, przypomnienia albo plan wewnątrz Car Assistant (stacje, części, lista zadań dla samochodu) | **integrację** | żadnego – tylko opis (`plugin.json`) | [sekcja 3](#3-twoja-pierwsza-integracja-bez-kodu) |
| wartości z usługi internetowej, która odpowiada **JSON** (token albo logowanie u dostawcy) | **wtyczkę z konektorem** | żadnego – opis adresów i ścieżek | [konektory](plugins.pl.md#konektory-bez-kodu-connector) |
| informacje z usługi internetowej albo konta w chmurze, do którego się loguję, aplikacji, urządzenia – gdy to wymaga więcej | **wtyczkę z usługą** | mały program w Pythonie | [sekcja 4](#4-twoja-pierwsza-wtyczka-z-usługą) |
| od czasu do czasu wysyłać wartości z własnego skryptu albo urządzenia w samochodzie | **wtyczkę bez usługi** | twój skrypt: jedno żądanie HTTP | [sekcja 5](#5-wtyczka-bez-usługi-twój-własny-skrypt) |
| całe narzędzie z własnymi stronami wewnątrz aplikacji | integrację z usługą | mały program | [przewodnik po wtyczkach, sekcja 5](plugin-guide.pl.md#5-własna-usługa) |

Nie jesteś pewien? Zacznij od pierwszego wiersza: integracja nie może zrobić żadnej szkody, bo nic z niej nie jest uruchamiane.

## 2. Jak części do siebie pasują

```
ty i twoja rodzina  -->  Car Assistant      aplikacja: strony, dane, kopie zapasowe, powiadomienia
                               ^
                               |  jedne drzwi: API wtyczek (token, docs/api.md)
                               |
                          wtyczka       -->  ZEWNĄTRZ: samochód, konto w chmurze, usługa internetowa, urządzenie
```

- Aplikacja nigdy sama nie rozmawia z samochodem ani z usługą internetową. Robi to **wtyczka** – i przekazuje to, czego aplikacja potrzebuje, przez **API wtyczek**, nic więcej.
- **Integracja** to tylko opis stron, przypomnień i planów. Nie ma tokenu i nie wywołuje żadnego API; Car Assistant ją rysuje i trzyma wpisy dla każdego samochodu.
- **Źródło** to repozytorium (GitHub, publiczne albo prywatne) z folderami `integrations/` i `plugins/`. Ludzie dodają źródło w aplikacji i instalują z niego – patrz [sources.md](sources.pl.md).
- Pakiet z **usługą** to program, który działa wewnątrz dodatku. To obcy kod, więc administrator musi go najpierw przeczytać i zatwierdzić ([plugins.md](plugins.pl.md#wtyczki-z-usługą)).

## Czego potrzebujesz

- Kopii tego repozytorium, Pythona 3.12 i wymagań aplikacji: `pip install -c carassistant/constraints.txt -r carassistant/requirements.txt`.
- Nic więcej. Nie potrzebujesz Home Assistant, żeby wypróbować pakiet: narzędzie poniżej uruchamia prawdziwy Car Assistant z danymi tymczasowymi i usuwa je, gdy je zatrzymasz.

Wszystkie polecenia uruchamia się w folderze repozytorium. `my-source` to dowolny folder, jaki chcesz: staje się twoim źródłem.

## 3. Twoja pierwsza integracja (bez kodu)

```
python tools/new_plugin.py my-notes --kind integration --out my-source
python tools/plugin_dev.py my-source/integrations/my-notes
```

Pierwsze polecenie tworzy folder `my-source/integrations/my-notes/` z `plugin.json` (strona „Notatki” z tytułem, notatką i przełącznikiem *Gotowe*) i zapisuje dla niego linię w `my-source/integrations/index.json`. Drugie uruchamia Car Assistant z już zainstalowaną integracją i wypisuje adresy: otwórz **jej stronę**. Dodaj notatkę – jest zapisywana dla samochodu „Dev car”.

Teraz coś zmień: otwórz `plugin.json`, zmień nazwę pola albo dodaj jedno (typy pól są w [integrations.md](integrations.pl.md)), zapisz. Narzędzie to zauważa, startuje od nowa, a ty wczytujesz stronę ponownie. `Ctrl-C` je kończy.

## 4. Twoja pierwsza wtyczka z usługą

```
python tools/new_plugin.py my-plugin --out my-source
python tools/plugin_dev.py my-source/plugins/my-plugin --set user=max --set password=secret
```

To tworzy `my-source/plugins/my-plugin/` z `plugin.json`, programem `service/main.py` i biblioteką pomocniczą `service/carassistant_sdk.py`. Narzędzie ją instaluje, **zatwierdza usługę za ciebie** (to twój komputer i twój kod) i pokazuje, co się dzieje – linie dziennika usługi i każde jej wywołanie API wtyczek:

```
  log  10:21:07 info  Service started (process 4711, port 52114, restarts so far 0)
  log  10:21:07 info  [info] sent odometer_km
  api  10:21:07 POST /data -> 200  odometer_km
```

`--set key=value` wypełnia ustawienie i kończy za ciebie konfigurację. Bez tego wtyczka czeka, a ty przeprowadzasz konfigurację w przeglądarce tak, jak zrobiłaby to osoba: *Skonfiguruj* na jej kafelku. Żeby zobaczyć całość w jedną sekundę – dla skryptu albo własnego testu – dodaj `--once`: narzędzie kończy się, gdy tylko wtyczka coś dostarczy (kod wyjścia 0).

### Zrób to po swojemu

Otwórz `service/main.py`. Dwa miejsca mówią `TODO`: `login()` (zaloguj się w usłudze internetowej) i `fetch()` (zapytaj ją o samochód i zwróć to, co wiesz). Cała reszta już jest:

| Piszesz | Co się dzieje |
|---|---|
| `ca.settings()` | to, co osoba wpisała na stronie ustawień twojej wtyczki |
| `ca.Http()` | klient usług internetowych: JSON wchodzi i wychodzi, ciasteczka dla sesji, kilka ponownych prób; zgłasza `ca.HttpError` przy odpowiedzi z błędem |
| `ca.State()` | mały plik w folderze danych na to, co usługa musi zapamiętać (sesja, otrzymany token) |
| `api.send(odometer_km=1234, ...)` | przekazuje wartości do Car Assistant przez API wtyczek – nazwy są w [api.md](api.pl.md) |
| `ca.log("...")` | linia dla strony dziennika twojej wtyczki (nigdy hasło ani token) |
| `@ca.route("POST", "/my-plugin/check")` | trasa twojej usługi – ta jest krokiem *Sprawdź logowanie* przepływu konfiguracji |
| `return ca.passed("Logged in.")`, `ca.failed("Wrong password.")`, `ca.ask("code", message="A code was sent by SMS.")` | odpowiedzi trasy `check`; `ask` przywraca krok z jednorazowym polem na kod ([plugins.md](plugins.pl.md#przepływ-konfiguracji-setupflow)) |
| `api.bearer()` | token dostępu z logowania osoby u dostawcy (OAuth 2.0), zawsze świeży – patrz niżej |
| `ca.run(poll, every=60)` | wywołuje `poll()` co 60 sekund; nieudane wywołanie jest zapisywane i ponawiane później, nigdy nie kończy usługi |

Ustawienia, które widzi osoba (nazwa użytkownika, hasło, przełącznik ...), są opisane w `plugin.json` w `settings`; kroki konfiguracji w `setup.flow` (oba są wyjaśnione w [plugins.md](plugins.pl.md)). `service.connects` nazywa adresy internetowe, z którymi rozmawia twój program: jest pokazywane na stronie zatwierdzenia, żeby ludzie wiedzieli, co zatwierdzają.

### Logowanie u dostawcy (OAuth 2.0)

Dla usługi internetowej, która loguje ludzi na własnej stronie (robi tak większość chmur samochodowych), utwórz wtyczkę z `--login oauth`:

```
python tools/new_plugin.py my-plugin --login oauth --out my-source
```

Konfiguracja ma wtedy krok typu `oauth`: osoba rejestruje aplikację u dostawcy, wpisuje jej identyfikator klienta i się loguje; **Car Assistant przechowuje tokeny i je odnawia**, a twoja usługa wywołuje tylko `api.bearer()` po bieżący. Dopóki ktoś się nie zaloguje, wtyczka czeka (`waiting for the login` w dzienniku); wygasłe logowanie pokazuje na kafelku *Zaloguj się ponownie*. Szczegóły – dwa sposoby, w jakie przeglądarka wraca, co jest przechowywane jak bezpiecznie – są w [plugins.md](plugins.pl.md#przepływ-konfiguracji-setupflow). Logowanie kodem z SMS albo z aplikacji uwierzytelniającej nie potrzebuje OAuth: robi to krok `check` z jednorazowym polem `ask`.

Zapisz plik, a narzędzie ponownie spakuje i uruchomi wtyczkę. Strona dziennika wtyczki w aplikacji (*Dzienniki* na jej kafelku) pokazuje te same linie przy włączonym przełączniku debugowania – narzędzie włącza go za ciebie.

## 5. Wtyczka bez usługi: twój własny skrypt

Jeśli urządzenie w samochodzie albo twój skrypt potrafi wysłać żądanie HTTP, nie potrzebujesz żadnego programu wewnątrz Car Assistant:

```
python tools/new_plugin.py my-device --no-service --out my-source
python tools/plugin_dev.py my-source/plugins/my-device
```

Narzędzie wypisuje adres API wtyczek, numer samochodu i **token**, oraz polecenie `curl`, które możesz skopiować:

```
  Plugin API       http://127.0.0.1:52114/api/v1/vehicles/1/...   token: ca_...
                   try: curl -H 'Authorization: Bearer ca_...' -H 'Content-Type: application/json' \
                             -d '{"odometer_km": 1000}' http://127.0.0.1:52114/api/v1/vehicles/1/data
```

Uruchom je: wywołanie pojawia się w narzędziu jako `api ... POST /data -> 200`. Twój własny skrypt robi to samo – patrz `docs/examples/push_data.py` i listę pól w [api.md](api.pl.md). W prawdziwej aplikacji wtyczka bez usługi znajduje swój token na stronie ustawień.

## 6. Sprawdź, opublikuj

1. `python tools/check_plugin.py my-source/plugins/my-plugin` – sprawdzenie, które aplikacja robi, gdy czyta pakiet. Nazywa literówki w kluczach, błędne ikony, brakujące pliki. Zanim zip istnieje, mówi ci o zipie.
2. Wtyczka **z usługą** jest wydawana jako `package.zip`: `python tools/build_plugin_package.py my-source my-plugin` buduje go (za każdym razem tak samo) i zapisuje jego sumę kontrolną na liście źródła.
3. `python tools/check_source.py my-source` – całe źródło, tak jak czyta je aplikacja. Błędy kończą się kodem wyjścia 1; wskazówki nie.
4. Umieść `my-source` w repozytorium GitHub (publicznym albo prywatnym z kluczem dostępu). W aplikacji: *Wtyczki* (albo *Integracje*) *→ Źródła*: dodaj adres repozytorium. Potem *Dodaj → Lista aktualizacji*, stuknij swój pakiet, zainstaluj. Usługa czeka na zatwierdzenie: *Zarządzaj → Sprawdź i zatwierdź*.
5. Nowa wersja: podnieś `version` w `plugin.json` i na liście, dodaj sekcję `## 1.2.0 - date` do `CHANGELOG.md` (ludzie czytają ją w oknie aktualizacji, [jak](sources.pl.md#lista-zmian-pakietu)), zbuduj zip ponownie, wypchnij. Ludzie naciskają *Sprawdź aktualizacje*.

Wszystko jest wyjaśnione w [sources.md](sources.pl.md); repozytorium może też samo się sprawdzać co tydzień ([docs/examples/source-ci.yml](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml)). Jak wydać swój pakiet innym ludziom, krok po kroku: [Udostępnij swoją wtyczkę](publish.pl.md).

## Gdy coś nie działa

| Widzisz | Spróbuj |
|---|---|
| `the package is not accepted: ...` | narzędzie czyta pakiet tak jak aplikacja: tekst nazywa, co jest nie tak. `tools/check_plugin.py` mówi więcej. |
| usługa startuje, ale nic nie przychodzi | spójrz na linie `log`: linia `poll failed (1): ...` ma powód. `404` z usługi internetowej oznacza błędny adres; `401` błędne logowanie. |
| `Login failed: ...` w kroku *Sprawdź logowanie* | odpowiedź twojej trasy `check`: `{"ok": false, "message": "..."}` to to, co czyta osoba. Nigdy nie wkładaj do niej hasła. |
| dziennik mówi `unreachable` | usługa nie mogła dosięgnąć API wtyczek: aplikacja nie działa – tak jak wtedy, gdy uruchamiasz `main.py` ręcznie. Uruchom ją przez narzędzie albo aplikację. |
| aplikacja mówi, że usługa czeka na zatwierdzenie | w prawdziwej aplikacji administrator zatwierdza ją w *Zarządzaj → Sprawdź i zatwierdź*. Narzędzie robi to za ciebie. |
| wtyczka nie pojawia się w aplikacji po wypchnięciu | *Lista aktualizacji* w *Dodaj*; lista źródła (`index.json`) musi ją nazywać, a jej folder musi mieć taką samą nazwę jak jej `id`. |

## Użyte tu słowa

| Słowo | Znaczenie |
|---|---|
| **Dodatek** | sam Car Assistant, działający w Home Assistant (albo, do wypróbowania, uruchomiony przez narzędzie na twoim komputerze) |
| **Integracja** | dodatek opisany w `plugin.json`: strony, przypomnienia, plany. Bez kodu, bez tokenu |
| **Wtyczka** | połączenie ze światem zewnętrznym. Dostaje token i rozmawia z aplikacją przez API wtyczek |
| **Usługa** | program wtyczki, działający wewnątrz dodatku. Wymaga zatwierdzenia przez administratora |
| **API wtyczek** | jedne drzwi od wtyczki do aplikacji: `POST /api/v1/vehicles/<id>/data` i kilka innych ([api.md](api.pl.md)) |
| **Pakiet** | folder integracji albo wtyczki: `plugin.json`, a dla usługi jej pliki i `package.zip` |
| **Źródło** | repozytorium z `integrations/` i `plugins/` oraz listą (`index.json`) w każdym |
| **Token** | klucz wtyczki do API wtyczek. Jeden na wtyczkę i samochód |
| **Przepływ konfiguracji** | kroki, które osoba przechodzi za pierwszym razem (tekst, logowanie, sprawdzenie, token, pliki) |
| **Kafelek** | karta pakietu na liście, z jego przyciskami |

## Dokąd dalej

- [plugin-guide.md](plugin-guide.pl.md) – cała droga na jednej stronie, jako materiał źródłowy.
- [plugin-ai.md](plugin-ai.pl.md) – niech wtyczkę napisze asystent AI: polecenie do skopiowania i zasady, których musi przestrzegać.
- [publish.md](publish.pl.md) – wydaj swój pakiet przez źródło i utrzymuj go aktualnym.
- [plugins.md](plugins.pl.md) – każdy klucz `plugin.json`: ustawienia, przepływ konfiguracji, usługi, pliki, kafelki.
- [integrations.md](integrations.pl.md) – strony, przypomnienia, plany.
- [api.md](api.pl.md) – każde pole i sposób wysyłania wartości.
- [examples/](examples/README.pl.md) – małe kompletne punkty wyjścia.
