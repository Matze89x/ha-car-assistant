# Dostawcy cen paliw

[🇬🇧 English](fuel-providers.md) · [🇩🇪 Deutsch](fuel-providers.de.md) · 🇵🇱 Polski

Ceny paliw różnią się w zależności od kraju, więc Car Assistant nie ma wbudowanej usługi cen „dla całego świata”. Zamiast tego jest **otwarty interfejs**: dostawca to **jeden plik JSON**, który mówi aplikacji, gdzie jest otwarta usługa HTTP/JSON, jak zapytać ją o stacje wokół punktu i które pole odpowiedzi czym jest. Plik jest tylko czytany, nigdy uruchamiany; używane są tylko adresy `https`; nic nie jest żądane, dopóki ktoś nie wyszuka stacji.

Wbudowane: **Tankerkönig** (Niemcy, wymaga twojego własnego darmowego klucza pod kołem zębatym na stronie paliwa), **OpenStreetMap** (stacje wszędzie, bez cen) oraz dostarczane pliki w `carassistant/app/carassistant/fuelproviders/` (dziś Francja i Austria). **Twoje własne pliki** trafiają do folderu `fuelproviders/` w folderze danych dodatku (`/data/fuelproviders/` w Home Assistant, osiągalny przez wybrane przez ciebie dodatki `share`/File editor); mają pierwszeństwo przed dostarczonym plikiem o tym samym `id`. Najpierw wybierany jest dostawca kraju twojego Home Assistant.

## Plik

```json
{
  "id": "fr",
  "name": "France - prix des carburants (data.gouv.fr)",
  "countries": ["FR"],
  "license": "Licence Ouverte 2.0",
  "attribution": "Prices: Ministère de l'Économie / data.economie.gouv.fr, Licence Ouverte 2.0",
  "url": "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/prix-des-carburants-en-france-flux-instantane-v2/records",
  "params": { "where": "within_distance(geom, geom'POINT({lon} {lat})', {radius_km}km)", "limit": "100" },
  "items": "results",
  "fields": { "lat": "geom.lat", "lon": "geom.lon", "name": "{adresse}", "address": "{cp} {ville}" },
  "prices": { "e5": "sp95_prix", "e10": "e10_prix", "diesel": "gazole_prix" },
  "max_radius_km": 25
}
```

- `id` (a–z, 0–9, `-`, `_`; nie `osm` ani `tankerkoenig`), `name`, `countries` (kody ISO: dostawca jest tam oferowany jako pierwszy), `license` i `attribution` (**pokazywane obok cen – zachowaj to, o co prosi właściciel danych**).
- `url` (https), `method` (domyślnie `GET`, albo `POST`), `params`, `headers`: wartości mogą zawierać `{lat}`, `{lon}`, `{radius_km}`, `{radius_m}` i `{key}`.
- `key`: `{"param": "apikey", "url": "https://where-to-get-one"}` albo `{"header": "X-Key", ...}`. Osoba wpisuje własny klucz pod kołem zębatym na stronie paliwa (nie ma wbudowanego klucza); bez niego o nic się nie pyta. Dostawca z `countries` I `key` sprawia też, że wyszukiwanie stacji czeka: dopóki kraj instalacji jest jednym z nich, żaden klucz nie jest zapisywany i żadne inne źródło nie jest wybierane pod kołem zębatym, karta wyszukiwania nazywa dostawcę w żółtej notatce (z linkiem do `url`), dwóch przycisków wyszukiwania nie widać, a pole na adres stoi tam szare.
- `items`: gdzie w odpowiedzi jest lista stacji (ścieżka z kropkami, puste = sama odpowiedź). `fields`: ścieżki z kropkami (`geom.lat`) albo szablony z polami w nawiasach klamrowych (`{street} {number}`) dla `lat`, `lon`, `name`, `brand`, `address`, `open` (true/false).
- `fuel_codes` i `price`, dla usługi, którą pyta się o jedno paliwo naraz (Austria): `fuel_codes` podaje wartość `{fuel}` dla każdego paliwa, `price` pole ceny w odpowiedzi.
- `prices`: które pole trzyma cenę `e5`, `e10`, `diesel`. `price_scale` mnoży ceny (domyślnie 1). `max_radius_km` (1–100). Plik z `prices` **albo** `price` jest źródłem cen: listy pokazują kolumnę ceny, znak otwarcia i zaznaczoną najtańszą; plik bez żadnego z nich wymienia same stacje (jak OpenStreetMap).

Odpowiedź dostawcy jest przechowywana pięć minut na obszar. Szanuj proszę warunki usługi, na którą kierujesz plik.

Pakiety ze źródeł (jak wtyczki) dla dostawców mogą nadejść; format pliku zostaje ten sam.
