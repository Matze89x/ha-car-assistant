# Dostawcy punktów ładowania

[🇬🇧 English](charge-providers.md) · [🇩🇪 Deutsch](charge-providers.de.md) · 🇵🇱 Polski

Auta elektryczne znajdują punkty ładowania wokół auta (albo wokół ciebie) na stronie **Ładowanie** pojazdu: z wtyczkami i ich mocą, posortowane według odległości albo mocy, filtrowane przez *co najmniej 22 / 50 / 150 kW*. Wtyczki są wtyczkami auta: wpisz jego **wtyczkę AC** i **wtyczkę szybkiego ładowania** (*Type 2, Type 1, NACS / CCS, CHAdeMO, NACS*) raz w dowodzie pojazdu (*Energia*), a wyszukiwanie pokaże tylko punkty, które mają jedną z nich – w wyszukiwaniu nie ma niczego do wybrania (bez wpisu pokazuje każdą wtyczkę i mówi, gdzie ją wpisać). Nic nie jest żądane, zanim naciśniesz szukaj, i nic nie jest wysyłane nigdzie indziej niż do wybranego źródła.

**Czego nie potrafi powiedzieć: czy punkt jest teraz wolny.** Żadne otwarte źródło nie dostarcza tego wiarygodnie (Open Charge Map ma status zbierany od ludzi, OpenStreetMap żadnego; dane na żywo, które operatorzy w UE muszą publikować, trafiają do krajowych punktów dostępu w formacie, który różni się w zależności od kraju). Strona to mówi i nie pokazuje niczego, czego nie wie.

## Źródła

| Źródło | Klucz | Dane | Licencja |
|---|---|---|---|
| **OpenStreetMap** (wbudowane) | brak | pozycja, nazwa, operator, wtyczki i moc w takim zakresie, w jakim mapa je ma (`amenity=charging_station`, `socket:*`), opłata, godziny otwarcia, dostęp | ODbL – pod listą pokazywane jest *© OpenStreetMap contributors*. Pytane przez publiczne API Overpass, jedno żądanie na obszar co pięć minut, z identyfikującym User-Agent |
| **Open Charge Map** (dostarczane jako plik) | darmowy klucz **własny** (openchargemap.org -> profil -> *my apps*) | rejestr światowy: wtyczki, moc, operator, punkty, koszt użycia, status | Dane mają **mieszane licencje**. Car Assistant prosi tylko o dane z otwartą licencją (`opendata=true`) i pod każdym punktem podaje **dostawcę jego danych**. Wkłady ludzi to CC BY 4.0 |

Nie ma wbudowanego klucza: swój wpisujesz pod kołem zębatym na stronie Ładowanie. Bez niego nic nie jest pytane u Open Charge Map.

**Wyszukiwanie czeka na swoje źródło** – tak jak wyszukiwanie paliwa ([fuel-providers.md](fuel-providers.pl.md)). Tam, gdzie Home Assistant podaje swój kraj, wyszukiwanie nie jest otwarte, dopóki źródło nie będzie gotowe: karta mówi o tym w żółtej notatce, a dwóch kart, pola adresu i filtrów nie da się nacisnąć. Źródło jest gotowe, gdy jego **klucz jest zapisany** (jest wtedy używane jako pierwsze, przed OpenStreetMap), gdy nie potrzebuje klucza (własny plik dla twojego kraju, patrz niżej) albo gdy **wybierzesz OpenStreetMap** pod kołem zębatym (*Strona zaczyna od*), który klucza nie potrzebuje. Tam, gdzie Home Assistant nie podaje swojego kraju, nic nie czeka i używane jest OpenStreetMap.

## Twoje własne źródło (plik JSON)

Tak jak dostawcy cen paliw ([fuel-providers.md](fuel-providers.pl.md)) źródło to **jeden plik JSON** – dane, nigdy kod – w `<folder danych>/chargeproviders/`. Wzorem jest dostarczany `chargeproviders/ocm.json`:

```json
{
  "id": "x",
  "name": "Example register",
  "countries": ["NO"],
  "license": "CC BY 4.0",
  "attribution": "Charging points: Example register, CC BY 4.0",
  "url": "https://api.example.com/charging",
  "params": { "lat": "{lat}", "lon": "{lon}", "km": "{radius_km}" },
  "key": { "header": "X-API-Key", "url": "https://example.com/get-a-key" },
  "items": "results",
  "fields": {
    "lat": "position.lat", "lon": "position.lon", "name": "{title}", "address": "{street}, {zip} {town}",
    "operator": "operator.name", "points": "numberOfPoints", "fee": "usageCost", "hours": "openingHours",
    "access": "access", "provider": "{dataProvider}", "operational": "status.operational"
  },
  "connections": { "path": "connectors", "type": "type", "kw": "powerKW", "count": "quantity" },
  "max_radius_km": 25
}
```

- `id` (`a-z`, `0-9`, `-`, `_`; nie `osm`), `name`, `countries` (kody ISO: źródło jest tam oferowane jako pierwsze), `license` i `attribution` (**pokazywane przy wynikach – zachowaj to, o co prosi właściciel danych**).
- `url` (tylko https), `method` (`GET` albo `POST`), `params`, `headers`: wartości mogą zawierać `{lat}`, `{lon}`, `{radius_km}`, `{radius_m}` i `{key}`.
- `key`: `{"param": "apikey", "url": "..."}` albo `{"header": "X-Key", "url": "..."}`. Osoba wpisuje własny klucz; bez niego o nic się nie pyta, a strona o tym mówi. Klucz wędruje w nagłówku albo parametrze, jest przechowywany tylko na serwerze i nigdy nie trafia do dziennika.
- `items`: gdzie w odpowiedzi jest lista (ścieżka z kropkami, puste = sama odpowiedź). `fields`: ścieżki z kropkami (`position.lat`) albo szablony z polami w nawiasach klamrowych (`{street} {number}`); wymagane są tylko `lat` i `lon`. `provider` nazywa dostawcę danych punktu (pokazywanego pod nim), `operational` to pole true / false.
- `connections`: `path` to lista wtyczek jednego punktu, `type` nazwa wtyczki (słowa są mapowane na *CCS, Type 2, CHAdeMO, NACS, Type 1, gospodarcze, inne*), `kw` moc, a `count` ile ich jest.
- `max_radius_km` (1 do 100). Odpowiedź jest przechowywana pięć minut na obszar.

Plik, którego nie da się użyć (nie https, brak współrzędnych, zajęte id), jest ignorowany z notatką w dzienniku. **Szanuj proszę warunki usługi, na którą kierujesz plik** – zwłaszcza jej licencję i to, o co prosi przy podawaniu źródła. Pliki dla innych regionów można udostępniać jako przykłady w tym repozytorium.

## Nie ujęte (jeszcze)

- **Rejestr punktów ładowania Bundesnetzagentur** (Niemcy, CC BY 4.0, 50 MB CSV z codzienną usługą internetową) i inne rejestry krajowe: to listy, a nie usługi „zapytaj wokół punktu”, więc nie pasują do pliku dostawcy. Pakiet krajowy czytany offline może nadejść.
- **Dostępność na żywo** z krajowych punktów dostępu UE (DATEX II): do dodania dla kraju, gdy kanał da się wykorzystać bez umowy.
