# Zbuduj wtyczkę – przewodnik

[🇬🇧 English](plugin-guide.md) · [🇩🇪 Deutsch](plugin-guide.de.md) · 🇵🇱 Polski

> **Pierwszy raz?** [start-here.md](start-here.pl.md) robi to samo w krokach, które możesz uruchomić: `tools/new_plugin.py` tworzy folder, `tools/plugin_dev.py` uruchamia go w prawdziwym Car Assistant na twoim komputerze. Ta strona to materiał źródłowy. **Z asystentem AI?** [plugin-ai.md](plugin-ai.pl.md) zawiera polecenie do skopiowania i zasady dla jazd i zapłonu.

Wtyczka to **połączenie ze światem zewnętrznym**: samochodem, usługą internetową, do której się logujesz, kontem w chmurze, urządzeniem. Ta strona prowadzi cię od zera do działającej wtyczki w źródle. Szczegóły: [plugins.md](plugins.pl.md) (pakiet), [api.md](api.pl.md) (API wtyczek), [icons.md](icons.pl.md), [sources.md](sources.pl.md).

## 1. Folder
W źródle (repozytorium GitHub, publicznym albo prywatnym z kluczem) wtyczka to folder:
```
plugins/my-plugin/
  plugin.json          opis (wymagany)
  service/main.py      opcjonalnie: własny program, który działa w dodatku
  package.zip          zbudowany z folderu (tylko dla wtyczki z usługą)
plugins/index.json     lista: {"packages": [{"id": "my-plugin", "name": "...", "version": "1", "icon": "wrench", "sha256": "..."}]}
```
Nazwa folderu to `id` wtyczki. Zacznij od `python tools/new_plugin.py my-plugin --out <twoje źródło>` (tworzy folder, usługę i linię listy) albo skopiuj `docs/examples/echo-service/`.

## 2. plugin.json
```
{"id": "my-plugin", "kind": "plugin", "name": "My plugin", "version": "1", "icon": "wrench",
 "description": "One sentence for the tile.", "author": "Name",
 "docs": "A longer text for the page Interfaces.",
 "l10n": {"de": {"name": "Mein Plugin", "description": "Ein Satz für die Kachel."}},
 "settings": [ ... ], "interfaces": [ ... ], "service": { ... }, "downloads": [ ... ], "connection_file": { ... }, "setup": { ... }}
```
Utrzymuj `version` w `plugin.json` i w indeksie taką samą; wyższa liczba oferuje *Aktualizację*. Wybierz `icon` z [icons.md](icons.pl.md).

## 3. Co użytkownik może ustawić (settings)
Opisz opcje jako JSON – aplikacja rysuje je na **stronie ustawień** wtyczki (przełączniki, wybory, suwaki, listy, nagłówki, ...). Wszystkie typy, `show_if`, walidacja i to, co otrzymuje usługa: [plugins.md](plugins.pl.md#strona-ustawień). Przykład:
```
"settings": [
  {"type": "section", "label": "Account"},
  {"key": "user", "type": "text", "label": "User name", "required": true},
  {"key": "pass", "type": "password", "label": "Password"},
  {"key": "mode", "type": "radio", "label": "Mode", "options": [{"value": "a", "label": "Auto"}, {"value": "b", "label": "Own"}], "default": "a"},
  {"key": "url", "type": "url", "label": "Address", "show_if": {"key": "mode", "equals": "b"}},
  {"key": "feeds", "type": "multiselect", "label": "Feeds", "options": [{"value": "news", "label": "News"}, {"value": "wx", "label": "Weather"}]}
]
```
Hasła (loginy do usług internetowych) zostają poza kopiami zapasowymi pojazdu i nigdy nie są pokazywane ani zapisywane w dzienniku.

Pola ustawienia oznaczone `"advanced": true` są złożone pod *Ustawienia zaawansowane* w przewodniku konfiguracji.

## 4. Rozmowa z aplikacją (API wtyczek)
Wtyczka dostaje token (wtyczka **bez** usługi: na swojej stronie ustawień; **z** usługą: dodatek daje jej `CA_API_TOKEN`) i wysyła to, co wie: `POST /api/v1/vehicles/<id>/data`, `/track`, `/events`, `/signals`, `/refuel`, `/logs`; czyta `control` dla przełącznika debugowania i interwału. Którą drogą dla jakich danych: [plugins.md](plugins.pl.md#którędy-jakie-dane), wszystkie pola: [api.md](api.pl.md). Wysyłaj tylko to, co prawdziwe; nigdy nie zgaduj.

## 5. Własna usługa
Gdy wtyczka potrzebuje programu (żeby gdzieś się zalogować, pobrać strony, udostępnić pliki urządzeniu), dodaj `"service": {"entry": "service/main.py", "requirements": [...], "routes": [{"prefix": "/my/", "public": true}], "connects": ["api.example.com"]}`. Działa **w dodatku**, dopiero po zatwierdzeniu przez administratora, z `CA_PORT`, `CA_API_URL`, `CA_API_TOKEN`, `CA_VEHICLE_ID`, `CA_DATA_DIR` i `settings.json` (z typami). Wszystko o zasadach, limitach i zatwierdzeniu: [plugins.md](plugins.pl.md#wtyczki-z-usługą). Zip i sumę kontrolną zbudujesz przez `python tools/build_plugin_package.py <folder źródła> <id>`.

**Całe narzędzie z własną stroną** (edytor, pulpit): *integracja* też może nieść usługę – wtedy bez tokenu i API wtyczek – i pokazywać swoje strony jako stronę `kind: "frame"`: aplikacja dodaje tylko swój nagłówek (wstecz, nazwa, wersja), a strona jest twoja, w wyglądzie samochodu. Wszystko o tym (parametry, nagłówki, limity, zestaw wyglądu, kafelki mapy): [plugins.md](plugins.pl.md#strona-usługi-jako-osobna-strona-kind-frame).

## 6. Pliki do pobrania
Usługa może udostępnić dowolny plik na jednej ze swoich tras (pliki binarne, `Content-Disposition` i `Content-Type` przechodzą; najwyżej 16 MB na odpowiedź). Żeby dać osobie przycisk w aplikacji, wymień go w `plugin.json`:
```
"downloads": [{"label": "Data package", "path": "/my/pack.zip", "note": "for the vehicle display"}]
```
Ścieżka musi leżeć pod jedną z tras usługi. Przyciski pokazują się na kafelku wtyczki w *Zarządzaj* (gdy działa); pliki (aktualizacja, pakiet odinstalowania) są oferowane na karcie *Ogólne* strony ustawień i w przewodniku konfiguracji; plik połączenia z tokenem tylko przez przewodnik. **Publiczna** trasa jest osiągalna dla każdego (urządzenie bez logowania); **niepubliczna** tylko z Home Assistant albo dla zalogowanej osoby. **Pliki binarne, które nie potrzebują usługi** (program dla samochodu, gotowy pakiet karty SD) trafiają do `files` / `bundles`: patrz [plugins.md](plugins.pl.md#pliki-pakietu-pobrania-bez-usługi). Zwykły plik, który zawiera token i ustawienia, to `connection_file` (patrz [plugins.md](plugins.pl.md#plik-połączenia)).

## 7. Powiedz, co oferujesz (Interfejsy)
Dodaj `docs` i `interfaces`, żeby strona *Informacje* twojej wtyczki dokumentowała każdy interfejs, który wysyła, czyta albo oferuje: [plugins.md](plugins.pl.md#strona-interfejsy-pakietu). Strona pokazuje też to, czego wtyczka naprawdę użyła (adresy i nazwy pól, nigdy wartości).

Wtyczka z plikiem połączenia może przynieść **przewodnik konfiguracji** (`setup`): trzy stałe kroki – sprawdzenie (adres i VIN), token i ustawienia, pliki i instrukcje – pokazane na jednej stronie z jej strony ustawień. Plik połączenia przyjmuje `{vin}` i `{url}`; usługa znajduje `external_url` i `vehicle_vin` w swoim `settings.json`. Wszystko to jest w [plugins.md](plugins.pl.md#przewodnik-konfiguracji-setup).

## 8. Sprawdź, opublikuj, zaktualizuj
0. Gdy budujesz: `python tools/plugin_dev.py plugins/my-plugin` uruchamia pakiet w prawdziwym Car Assistant na twoim komputerze, zainstalowany i zatwierdzony, i pokazuje linie dziennika usługi oraz każde jej wywołanie API wtyczek ([start-here.md](start-here.pl.md)).
1. `python tools/check_plugin.py plugins/my-plugin` – nazywa literówki, błędne ikony, brakujące pliki, błędną sumę kontrolną.
2. Zatwierdź razem folder, `package.zip` i `plugins/index.json`.
3. W aplikacji: *Wtyczki → Dodaj → Lista aktualizacji*, stuknij swoją wtyczkę, zainstaluj. Z usługą: *Zarządzaj → Sprawdź i zatwierdź*.
4. Obserwuj ją: *Zarządzaj → Debugowanie* (tylko ta wtyczka) i *Dzienniki*: linie dziennika, to, co dodatek robi z usługą, i ruch. Dzienniki są przechowywane 1, 7 lub 30 dni.
5. Nowa wersja: podnieś `version` w `plugin.json` i indeksie, dodaj sekcję `## 1.2.0 - date` do `CHANGELOG.md` ([co pokazuje okno aktualizacji](sources.pl.md#lista-zmian-pakietu)), zbuduj zip ponownie, zatwierdź; ludzie naciskają *Sprawdź aktualizacje* i czytają, co nowego, zanim zaktualizują. Aktualizacja, którą naciska administrator, zachowuje zatwierdzenie dane przy instalacji.
6. Wydaj ją innym ludziom – publiczne źródło, prywatne, pojedynczy plik: [publish.md](publish.pl.md).

## 9. Integracje bez kodu: strony, przypomnienia, plany
*Integracja* nie ma programu ani tokenu: opisuje tylko to, co aplikacja ma narysować. Strony z polami z typami (także porównanie bajt po bajcie dla kodowań), przypomnienia po kilometrach albo tankowaniach, **plany** (rotacja, która przesuwa się z każdym tankowaniem), kafelki wartości dla Pulpitu i widżetów – wszystko to jest opisane w `plugin.json` – patrz [integrations.md](integrations.pl.md). Wtyczka tego samego samochodu może czytać i zapisywać wpisy strony integracji przez [API wtyczek](api.pl.md).

**Kontynuujesz później?** Wszystko, co pakiet może oferować, jest opisane w tym folderze: [plugins.md](plugins.pl.md) (format, ustawienia, pliki, usługi, kafelki, interfejsy), [integrations.md](integrations.pl.md) (strony, przypomnienia, plany), [api.md](api.pl.md) (co wtyczka wysyła i czyta), [sources.md](sources.pl.md) (publikowanie) i [icons.md](icons.pl.md). Oficjalne przykłady: [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources).

## 10. Struktura w skrócie – i jak przebudować pod nią wtyczkę
Każda wtyczka wygląda dla osoby tak samo, bez względu na to, z jakim samochodem, kontem w chmurze, aplikacją czy funkcją Home Assistant rozmawia. To, co **ty** decydujesz, to tylko to, co jest w środku:

| Miejsce | Czym jest | Gdzie to definiujesz |
|---|---|---|
| **Kafelek** (*Wtyczki → Zarządzaj*) | jedna linia przycisków: *Odinstaluj* (kosz), *Dzienniki*, *Ustawienia*, do trzech własnych przycisków, przycisk główny (*Skonfiguruj* za pierwszym razem, potem *Otwórz*) | `buttons` ([plugins.md](plugins.pl.md#kafelek-wtyczki-i-jego-przyciski-buttons)) |
| **Konfiguracja** (pierwszy raz) | twoje własne kroki: tekst, wymagania, formularz (nazwa użytkownika / hasło), sprawdzenie przez twoją usługę, token (tylko jeśli go chcesz), pliki, twoja strona, plik tworzony przez twoją usługę (ZIP) | `setup.flow` ([plugins.md](plugins.pl.md#przepływ-konfiguracji-setupflow)) |
| **Ustawienia** | pola, które osoba może później zmieniać; twoja usługa może sama zapisywać pola `value` / `service_writable` | `settings`, `settings_page` |
| **Dzienniki** | własna strona dziennika: wszystkie linie albo tylko problemy, pobranie tekstu; zapisywana przez ciebie przez `POST /logs` albo przez wyjście twojej usługi, gdy debugowanie jest włączone | nic do zdefiniowania – jest |
| **Twoje strony** | dowolna strona twojej usługi, swobodnie zaprojektowana, może zbierać dane albo czytać informacje | `pages` (`kind: "frame"`), osiągane przez przycisk `page` albo krok `page` |

**Przebudowa istniejącej wtyczki – lista kontrolna** (nic nie musi się zmienić, żeby wtyczka dalej działała; tak dostaje nową strukturę):

1. **Zachowaj to, co działa.** Każdy klucz `plugin.json`, którego dziś używasz, jest nadal czytany tak samo. Nowe klucze to dodatki: `buttons`, `setup.flow`.
2. **Zastąp stały przewodnik przepływem** tylko jeśli potrzebujesz więcej niż *sprawdzenie / token / pliki*: przenieś teksty kroków do kroków `flow` (`text`, `requirements`, `form` / `check`, `token`, `files`) w wybranej kolejności. Logowanie z nazwą użytkownika i hasłem to krok `check` z `"settings": ["user", "password"]` i trasa w twojej usłudze, która próbuje się zalogować i odpowiada `{"ok": true, "message": "Logged in as ..."}` albo `{"ok": false, "message": "Wrong password."}`.
3. **Wkładaj to, co osoba musi przeczytać, do stron, nie do tekstów**: strona dokumentacji to strona `kind: "frame"` plus wpis `buttons` (`"page": "docs"`); strona, która zbiera dane, wysyła je do twojej usługi.
4. **Spraw, żeby każda trasa, która coś robi, była prywatna** (`public: false`): `check`, `download`, `action` przycisku i trasy stron frame muszą leżeć pod niepubliczną ścieżką, w przeciwnym razie aplikacja je odrzuca. Trasa, którą samochód sam musi wywołać, zostaje publiczna, ale dodaj do niej `token_header` (patrz [plugins.md](plugins.pl.md)): aplikacja sprawdza wtedy token wtyczki, zanim twoja usługa zobaczy żądanie.
5. **Zapisuj to, co ważne**: `POST /api/v1/vehicles/<id>/logs` z `level` (`warn` / `error` dla tego, na co osoba powinna spojrzeć najpierw – strona dziennika filtruje po nich). Każda wtyczka ma własny dziennik; nic twojego nie pojawia się w cudzym i nic cudzego w twoim.
6. **Sprawdź pakiet**: `python tools/check_plugin.py <folder>` nazywa każdy klucz, który aplikacja po cichu zignorowałaby (literówka w kluczu, przycisk bez prawidłowej strony / trasy, krok, który nie pasuje do swojego typu). Potem zainstaluj go w **samochodzie demo** (*Po prostu zajrzyj*) albo na instancji deweloperskiej i przejdź *Skonfiguruj*, każdy przycisk i stronę dziennika przy 320 px i przy szerokości pulpitu.
7. **Opublikuj**: zbuduj `package.zip` (wtyczki z usługą), podnieś `version` i `sha256` w `index.json`, `python tools/check_source.py <źródło>`. *Aktualizacja*, którą naciska administrator, zachowuje zatwierdzenie dane przy instalacji (nic nie aktualizuje się samo) – więc nowa wersja nie może robić więcej, niż mówiła wcześniejsza; powiedz, co nowego, w dzienniku zmian.

Nic tu nie dotyka części specyficznych dla samochodu: jak rozmawiasz z samochodem, chmurą czy urządzeniem, zostaje w całości twoją sprawą.
