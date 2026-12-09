# Regiony karty awaryjnej

[🇬🇧 English](emergency.md) · [🇩🇪 Deutsch](emergency.de.md) · 🇵🇱 Polski

**Karta awaryjna** i **listy kontrolne** z [Awaria i wypadek](guide.pl.md#awaria-i-wypadek) (integracja, którą dodajesz sam) znają numery, pod które trzeba zadzwonić, i kroki do wykonania **dla regionu**. Region to **dane w pakiecie**, nie kod: dodanie twojego kraju oznacza dodanie jednego obiektu do pakietu. Nic w aplikacji nie musi się zmienić.

## Gdzie są regiony

W pakiecie integracji: klucz `"emergency": {"regions": [ ... ]}` jego `plugin.json` ([Integracje](integrations.pl.md)). Każdy region to jeden obiekt z **`id`**. Cztery są w oficjalnym pakiecie *Awaria i wypadek*:

| `id` | Nazwa | Opiera się na |
|---|---|---|
| `world` | Międzynarodowo (dowolny kraj) | – (podstawa, na której opiera się każdy inny region) |
| `eu` | Europa (UE) | Międzynarodowo |
| `de` | Niemcy | Europa |
| `pl` | Polska | Europa |

Dopóki nikt nie wybierze regionu, auto startuje z regionem **kraju aplikacji** (*Ustawienia → System → Region → Kraj*; zna go Home Assistant, a jeśli nie – język): *Niemcy*, *Polska* i *Europa* dla każdego innego kraju. Wyboru dokonujesz w ustawieniach integracji (*Region*): *Zgodnie z krajem aplikacji* albo jeden region. Region dodany do pakietu jest dopisywany także do wyboru `region` w `settings` w tym samym `plugin.json`.

Ponieważ regiony to dane pakietu, nowy kraj przychodzi z **aktualizacją pakietu** – bez nowej wersji Car Assistant. Pakiet mówi w `min_app`, jakiego Car Assistant potrzebuje ([Źródła](sources.pl.md)).

## Jak wygląda region

```json
{
  "id": "xx",
  "extends": "eu",
  "name": { "en": "Example country", "de": "Beispielland", "pl": "Przykładowy kraj" },
  "note": { "en": "Guidance for the Example country. It does not replace the instructions of the police.", "de": "...", "pl": "..." },
  "numbers": [
    { "id": "police", "number": "123", "label": { "en": "Police", "de": "Polizei", "pl": "Policja" } },
    { "id": "emergency", "number": "112", "label": { "en": "Fire brigade and ambulance" } }
  ],
  "lists": {
    "accident": {
      "title": { "en": "After an accident" },
      "steps": [ { "en": "Stop where it is safe and switch on the hazard lights." } ]
    }
  }
}
```

- **`extends`** nazywa region, na którym ten się opiera. To, co nazywa plik, **zastępuje** to, na czym się opiera: numer z tym samym `id`, listę z tym samym kluczem. Wszystko inne jest przejmowane. Łańcuch dowolnej długości działa; pętla jest przecinana.
- **`numbers`** są pokazywane na karcie i na końcu każdej listy. `number` zawiera cyfry, początkowy plus, spacje i `()-./`; nic więcej (sprawdza to test). Daj każdemu `id`, żeby region zbudowany na twoim mógł go zastąpić.
- **`lists`**: klucze, które zna aplikacja, to `accident`, `breakdown`, `fire` i `electric` (ostatni jest pokazywany tylko dla auta, które można ładować: wpisz `"only": "electric"` do listy). Inny klucz też działa i jest pokazywany po tych.
- **Teksty** to albo zwykły napis, albo obiekt z językiem na klucz. **Angielski jest językiem zapasowym**: pisz zawsze `en` oraz każdy inny język, który znasz. Brakujący język jest pokazywany po angielsku.

## Zasady pisania kroków

- Krótko, w kolejności, w jakiej się je wykonuje, jedna rzecz na krok, językiem osoby, która jest roztrzęsiona: *Włącz światła awaryjne*, a nie *System ostrzegawczy powinien zostać aktywowany*.
- Mów, co jest **przepisem kraju**, tylko gdy jesteś pewien i jest to stabilne (numer, obowiązek udzielenia pierwszej pomocy). Wszystko inne zostaje ogólne. Strona mówi w stopce, że listy to ogólne wskazówki, nie porada prawna; trzymaj się tego.
- Żadnych nazwisk, marek, prywatnych numerów. Numer musi być taki, pod który może zadzwonić każdy w kraju.

Region jest czytany z zainstalowanego pakietu: zmieniony pakiet (aktualizacja) jest podchwytywany od razu. Oficjalny pakiet mieszka w [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources) (`integrations/emergency`): nowy region dodaje się tam (pull request), żeby każdy, kto tam mieszka, miał go przy następnej aktualizacji pakietu.
