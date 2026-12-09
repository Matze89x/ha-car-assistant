# Dzienniki

[🇬🇧 English](logs.md) · [🇩🇪 Deutsch](logs.de.md) · 🇵🇱 Polski

Car Assistant prowadzi **dwa dzienniki**. Mówią co innego, a każdy jest miejscem, w którym szuka się jego własnego rodzaju kłopotów.

| | Dziennik dodatku | Strona *Dzienniki* wtyczki |
|---|---|---|
| **Gdzie** | Home Assistant: *Ustawienia → Aplikacje → Car Assistant → Dziennik* (albo *Ustawienia → System → Dzienniki*, potem wybierz aplikację) | W aplikacji: kafelek wtyczki → *Dzienniki* |
| **Co mówi** | Sama aplikacja: jak startuje, czego nie może osiągnąć, co poszło nie tak – a o poziom niżej, co robi | Co robi JEDNA wtyczka dla JEDNEGO auta: odczyty, uruchomienia, polecenia, logowania, życie jej usługi |
| **Ile** | Opcja `log_level` aplikacji (karta *Konfiguracja*, patrz niżej) | Problemy zawsze; linie ze szczegółami tylko gdy przełącznik *Debugowanie* tej wtyczki jest włączony (wyłącza się sam po kilku dniach) |
| **Przechowywany** | Przez Home Assistant | Przez aplikację: najnowsze linie każdej wtyczki; jak długo: *Ustawienia → System* |

## Poziomy dziennika dodatku

| `log_level` | Co widzisz |
|---|---|
| `error` | Tylko błędy: coś się zepsuło – runda zadania, usługa wtyczki, która zatrzymała się sama, nieudane logowanie – ze szczegółami, których potrzebuje programista. |
| `warning` (domyślny) | Błędy i ostrzeżenia: nie można połączyć się z Home Assistant albo brokerem MQTT, nie udało się wysłać powiadomienia, wtyczka ma kłopot z jedną ze swoich encji, źródło albo dostawca odpowiedział źle. To samo ostrzeżenie jest zapisywane raz na pięć minut; następne mówi *powtórzone 12x w ciągu ostatnich 6 min*. |
| `info` | I to, co robi aplikacja: start, baza danych, która poszła dalej, połączenie na żywo z Home Assistant, MQTT, odczyt źródeł, szukanie nowszej wersji, kopie zapasowe oraz linie, które aplikacja zapisuje dla wtyczek (odczyt rozpoczęty, polecenie wysłane, logowanie, usługa uruchomiona). |
| `debug` | I jedna linia dla każdej żądanej strony (`GET /v/{vid}/fuel -> 200 (31 ms)`) oraz jedna dla każdego dostarczenia wartości (`data from Home Assistant for vehicle 1: odometer_km: stored`). |

Zmień to w *Ustawienia → Aplikacje → Car Assistant → Konfiguracja*, zapisz i uruchom aplikację ponownie. `info` i `debug` służą do szukania problemu: potem wróć do `warning`. Aplikacja skonfigurowana, zanim ta strona istniała, zachowuje poziom, z którym została zapisana (`error` był wtedy domyślny).

Linia wygląda tak:

```text
2026-11-27 12:03:10 DEBUG   carassistant.http: GET /v/{vid}/fuel -> 200 (31 ms)
2026-11-27 12:03:11 DEBUG   carassistant.connectors: data from Home Assistant for vehicle 1: odometer_km: stored
2026-11-27 12:05:00 WARNING carassistant.plugins: [car 1] home-assistant: Home Assistant cannot be reached; trying again
```

Linie zaczynające się od `[car 1] home-assistant` to linie, które aplikacja zapisuje na stronie *Dzienniki* tej wtyczki, powiedziane tu także – dzięki temu jedno miejsce opowiada całą historię. To, co wtyczka wysyła lub drukuje sama, zostaje na jej własnej stronie.

## Czego w nim nigdy nie ma

Dziennik dodatku to to, co ludzie kopiują na forum, więc jest pisany tak, żeby można go bezpiecznie kopiować – na każdym poziomie:

- **Żadnego tokenu, hasła ani klucza.**
- **Żadnej wartości auta** (pozycja, przebieg, poziom paliwa ...): dostarczenie wymienia pola i to, co się z każdym stało (*zapisane*, *zignorowane*), nigdy liczby.
- **Żadnego adresu z liczbami albo tokenem, żadnego zapytania, żadnej treści.** Żądanie jest nazywane *wzorcem* swojej trasy (`/v/{vid}/fuel`), a nie tym, o co poproszono. Sprawdzenia watchdoga oraz pliki własnych stylów i skryptów aplikacji są pominięte.
- **Żadnego imienia i nazwiska.** Polecenie mówi, co zostało wysłane, nie kto nacisnął przycisk – to stoi na stronie *Dzienniki* wtyczki.
- **Żadnego swobodnego tekstu wtyczki.** To, co wtyczka wysyła do aplikacji albo drukuje, zostaje na jej własnej stronie *Dzienniki*.

Biblioteki, których używa aplikacja, są słyszalne dopiero od ostrzeżenia w górę, niezależnie od poziomu, więc `debug` pokazuje aplikację, a nie jej części.

Mimo to przeczytaj to, co kopiujesz, zanim to opublikujesz.
