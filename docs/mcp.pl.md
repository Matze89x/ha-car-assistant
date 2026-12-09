# Dostęp MCP (Claude Code)

[🇬🇧 English](mcp.md) · [🇩🇪 Deutsch](mcp.de.md) · 🇵🇱 Polski

Dzięki dostępowi MCP **Claude Code** (albo inny klient MCP) może zajrzeć do twojego Car Assistant i – jeśli pozwolisz – poprawiać wpisy. Służy do wspólnego z Claude szukania i naprawiania błędów: *„dlaczego spalanie diesla jest takie niskie?”*, *„popraw datę tego wpisu serwisowego”*.

Jest **domyślnie wyłączony** i zawsze pod twoją kontrolą.

## Czego potrzebujesz najpierw

MCP można włączyć tylko wtedy, gdy spełnione są wszystkie trzy warunki (karta ustawień mówi, którego brakuje):

1. **Użytkownik** istnieje (Ustawienia → Użytkownik).
2. **Twój zewnętrzny adres https** jest zapisany (Ustawienia → System → adres tej aplikacji).
3. **Port aplikacji jest otwarty** (Home Assistant: karta *Sieć* aplikacji).

**MQTT nie jest potrzebne.** Przełącznik *Czujniki w Home Assistant (MQTT)* tylko tworzy auta jako urządzenia w Home Assistant i nie ma nic wspólnego z Claude; zostaw go tak, jak jest. Nic więcej nie trzeba ustawiać w konfiguracji aplikacji w Home Assistant.

Jeśli któryś z warunków później zniknie (adres usunięty, port zamknięty), MCP od razu znów jest wyłączone.

## Włącz

1. Otwórz *Ustawienia → System → Dostęp MCP*.
2. Wybierz **poziom**:
   - **Wyłączone** – nic nie działa (domyślnie; punkt końcowy w ogóle nie odpowiada).
   - **Odczyt** – klient może przeglądać wszystko, co opisano niżej, ale niczego nie zmienia.
   - **Odczyt i zapis** – klient może też dodawać, zmieniać i usuwać wpisy aut.
3. Utwórz **klucz dostępu** (jeden klucz do wszystkiego). Co może, decyduje poziom powyżej – nie ma drugiego ustawienia.
4. Skopiuj klucz **teraz** – jest pokazywany tylko raz, a zapisywany jest tylko jego skrót. Jeśli zginie albo wycieknie, naciśnij **Odnów klucz**: powstaje nowy, a stary od razu przestaje działać (potem zmień go także w Claude).

## Połącz Claude Code

Claude Code dodaje serwer jednym poleceniem (strona klucza pokazuje je z wpisanym twoim adresem i kluczem):

```bash
claude mcp add --transport http car-assistant https://car.example.com/mcp --header "Authorization: Bearer cam_..."
```

Potem zapytaj Claude Code o coś w rodzaju *„wymień moje pojazdy”*. Adres to twój zewnętrzny adres https plus `/mcp`.

## Używaj z każdego miejsca: konektor na koncie Claude

*Własny konektor* należy do twojego konta Claude, więc jest w czacie w przeglądarce, w aplikacji na komputer i na telefonie – i z każdego z nich możesz pozwolić Claude uzupełniać twoje dane.

1. W Claude otwórz **Customize → Connectors → Add → Add custom connector** (nazwy w interfejsie Claude zależą od jego języka; konta zespołowe: Organization settings → Connectors).
2. Wpisz adres `https://twój-adres/mcp` – **bez portu**, takiego jak `:8443` (Claude się z nimi nie łączy), a serwer musi być osiągalny z internetu.
3. Najłatwiej: użyj adresu **z kluczem** ze strony klucza (`https://twój-adres/mcp/cam_...`) i resztę zostaw pustą. Bezpieczniej, jeśli twoje okno ma *Request headers*: użyj zwykłego adresu i dodaj nagłówek `Authorization` z wartością `Bearer cam_...`. Nie ma OAuth: aplikacja używa stałego klucza.
4. Zapisz, potem włącz konektor w czacie. Zapytaj na przykład: *„Spójrz na moje pojazdy i powiedz, jakich danych brakuje”* – Claude wywoła `data_gaps` i zapyta cię o wartości.

Nagłówków żądania nie można później zmienić: dla nowego klucza usuń konektor i dodaj go ponownie.

## Co może klient

| Narzędzie | Wymaga | Co robi |
|---|---|---|
| `app_info` | odczyt | wersja, etap, rozmiar, rodzaje wpisów |
| `list_vehicles` | odczyt | wszystkie pojazdy ze slugiem, nazwą, rodzajem paliwa, przebiegiem |
| `get_vehicle` | odczyt | wszystkie dane jednego pojazdu, wartości na żywo, co wymaga uwagi, liczby wpisów |
| `list_entries` | odczyt | wpisy jednego rodzaju (serwis, paliwo, terminy, zadania, opony, modyfikacje, części, przejazdy, liczniki), od najnowszych, stronicowane |
| `get_costs` | odczyt | koszty na dzień / tydzień / miesiąc i każdy wpis z ceną |
| `data_gaps` | odczyt | czego jeszcze brakuje: puste pola pojazdu, tankowania bez przebiegu / ilości / ceny, serwis bez kosztu lub przebiegu, zadania nigdy niewykonane, przejazdy bez miejsc |
| `get_logs` | odczyt | najnowsze linie dziennika wtyczek – przydatne, gdy coś nie działa |
| `list_plugins` | odczyt | wtyczki i integracje pojazdu: nazwa, wersja, włączona / wyłączona, skonfigurowana, ustawienia (sekrety ukryte) |
| `list_documents` | odczyt | dokumenty pojazdu (tytuł, kategoria, rozmiar – nie pliki) |
| `get_charging` | odczyt | sesje ładowania auta elektrycznego |
| `get_tyres` | odczyt | zalecane ciśnienie w oponach i komplety opon |
| `list_pages` | odczyt | strony, które integracje prowadzą dla pojazdu (na przykład *Kodowanie*): ich pola i ile wpisów ma każda |
| `list_page_entries` | odczyt | wpisy jednej takiej strony, stronicowane; dla kodowania także notatki i grupy jego bitów (kody dostępu nigdy nie są pokazywane) |
| `get_settings` | odczyt | język, jednostki, waluta oraz ile jest pojazdów / wtyczek / integracji |
| `add_entry` | zapis | dodaje wpis (błędne wartości są odrzucane z podaniem powodu) |
| `update_entry` | zapis | zmienia tylko podane pola wpisu |
| `update_vehicle` | zapis | uzupełnia dane podstawowe pojazdu (vin, tablica, marka, model, rok, ...) |
| `update_document` | zapis | zmienia tytuł, kategorię, datę, ważność lub notatkę dokumentu |
| `set_tyre_pressure` | zapis | ustawia zalecane ciśnienie w oponach na sezon |
| `add_page_entry` | zapis | dodaje wpis do strony integracji (sterownik na *Kodowanie*), z notatkami i grupami jego bitów |
| `update_page_entry` | zapis | zmienia podane pola wpisu; dodaje, zmienia lub usuwa notatki pojedynczych bitów; ustawia lub usuwa grupy bajtu |
| `delete_page_entry` | zapis | usuwa wpis takiej strony (nie można cofnąć) |
| `delete_entry` | zapis | usuwa wpis (nie można cofnąć) |

Wartości są w jednostkach bazowych (km, litry lub kWh, bar, °C, pieniądze jako zwykła liczba), niezależnie od jednostek wybranych do wyświetlania.

**Opisywanie kodowania.** Na stronie *Kodowanie* każdy sterownik ma wartość szesnastkową; dotknięcie bajtu otwiera jego osiem bitów, a każdy bit może mieć notatkę, bity, które do siebie należą, można zgrupować pod nazwą. Nikt nie może znać znaczenia bitu tylko z wartości szesnastkowej, więc notatki pisze osoba, która zna auto – albo, z dostępem do zapisu, razem z Claude: `list_page_entries` pokazuje sterowniki z ich `bit_notes` i `bit_groups`; `update_page_entry` je uzupełnia. **Notatka** jest adresowana jako `<bajt>.<bit>` (bajt liczony od 0 wzdłuż wartości szesnastkowej, bit 0–7, gdzie 0 jest najniższy, na przykład `12.5`), pusty tekst ją usuwa; **grupa** to bajt z `{"m": maska, "l": "nazwa"}`, gdzie maska to bity grupy jako jedna liczba (bity 2 i 3 = `12`; co najmniej dwa bity, grupy bajtu nie nakładają się), lista podana dla bajtu zastępuje grupy tego bajtu. Obowiązują te same kontrole co na stronie: *oryginalna* (fabryczna) wartość sterownika zostaje, gdy raz zostanie zapisana, kody dostępu nie są ani pokazywane, ani przyjmowane, a wszystko, co nie pasuje, jest odrzucane z podaniem powodu.

## Czego nigdy nie może

- zmieniać ustawień, użytkowników, haseł, kluczy, wtyczek, źródeł ani adresu aplikacji;
- pokazywać sekretów (haseł, tokenów, kluczy dostępu, zewnętrznego adresu);
- być używany z panelu Home Assistant, z innej strony internetowej (sprawdzany jest `Origin`) ani bez klucza.

## Bezpieczeństwo

- **Tylko https** i tylko dopóki spełnione są wszystkie wymagania.
- Jest **jeden klucz**, przechowywany tylko jako **skrót**; odnowienie albo usunięcie od razu odcina każdego klienta.
- Błędne klucze są spowalniane, a adres jest na jakiś czas blokowany po zbyt wielu próbach; każdy klucz ma limit 120 wywołań na minutę.
- **Wszystko, co robi klucz, jest zapisywane w dzienniku** (ostatnie wywołania są na karcie ustawień).
- Dostęp do zapisu zmienia prawdziwe dane. **Najpierw zrób kopię zapasową** (Ustawienia → System) i wybieraj *Odczyt*, chyba że chcesz, żeby Claude coś poprawił.
- Traktuj klucz jak hasło. Nie wkładaj go do repozytorium, czatu ani zrzutu ekranu.

## Gdy nie działa

| Objaw | Prawdopodobna przyczyna |
|---|---|
| `404` | MCP jest wyłączone, albo brakuje wymagania (patrz karta), albo użyłeś adresu panelu Home Assistant |
| `401` | błędny albo usunięty klucz |
| `403` | żądanie przyszło ze strony internetowej (`Origin`, który nie jest twoim adresem) |
| `429` | zbyt wiele błędnych kluczy z tego adresu (poczekaj 15 minut) albo ponad 120 wywołań na minutę |
| zapis jest odrzucany | klucz albo poziom serwera to *Odczyt* |
