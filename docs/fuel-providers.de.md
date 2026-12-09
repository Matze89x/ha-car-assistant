# Spritpreis-Anbieter

[🇬🇧 English](fuel-providers.md) · 🇩🇪 Deutsch · [🇵🇱 Polski](fuel-providers.pl.md)

Spritpreise sind von Land zu Land verschieden, deshalb hat Car Assistant keinen eingebauten Preisdienst für „die Welt“. Stattdessen gibt es eine **offene Schnittstelle**: Ein Anbieter ist **eine JSON-Datei**, die der App sagt, wo ein offener HTTP/JSON-Dienst liegt, wie man ihn nach den Tankstellen um einen Punkt fragt und welches Feld der Antwort was ist. Eine Datei wird nur gelesen, nie ausgeführt; es werden nur `https`-Adressen benutzt; es wird nichts angefragt, solange niemand nach Tankstellen sucht.

Eingebaut: **Tankerkönig** (Deutschland, braucht deinen eigenen kostenlosen Key unter dem Zahnrad der Tankseite), **OpenStreetMap** (Tankstellen überall, keine Preise) und die mitgelieferten Dateien in `carassistant/app/carassistant/fuelproviders/` (heute Frankreich und Österreich). **Eigene Dateien** kommen in den Ordner `fuelproviders/` im Datenordner der App (`/data/fuelproviders/` in Home Assistant); sie gehen einer mitgelieferten Datei mit gleicher `id` vor. Zuerst wird der Anbieter für das Land deines Home Assistant gewählt.

## Die Datei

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

- `id` (a-z, 0-9, `-`, `_`; nicht `osm` oder `tankerkoenig`), `name`, `countries` (ISO-Kürzel: dort wird der Anbieter zuerst angeboten), `license` und `attribution` (**steht neben den Preisen – halte ein, was der Dateninhaber verlangt**).
- `url` (https), `method` (`GET` oder `POST`), `params`, `headers`: Werte dürfen `{lat}`, `{lon}`, `{radius_km}`, `{radius_m}` und `{key}` enthalten.
- `key`: `{"param": "apikey", "url": "https://wo-man-einen-bekommt"}` oder `{"header": "X-Key", ...}`. Die Person trägt einen eigenen Key unter dem Zahnrad der Tankseite ein (es gibt keinen eingebauten); ohne ihn wird nichts angefragt. Ein Anbieter mit `countries` UND `key` lässt auch die Tankstellensuche warten: ist das Land der Installation eines davon, ist kein Key gespeichert und unter dem Zahnrad keine andere Quelle gewählt, nennt die Karte der Suche den Anbieter in einem gelben Hinweis (mit Link auf `url`), die zwei Such-Knöpfe werden nicht gezeigt und das Feld für eine Adresse steht grau da.
- `items`: wo die Liste der Tankstellen in der Antwort steht (Punkt-Pfad, leer = die Antwort selbst). `fields`: Punkt-Pfade (`geom.lat`) oder Vorlagen mit Feldern in Klammern (`{street} {number}`) für `lat`, `lon`, `name`, `brand`, `address`, `open` (true/false).
- `fuel_codes` und `price`, für einen Dienst, der je Kraftstoff abgefragt wird (Österreich): `fuel_codes` gibt den Wert von `{fuel}` je Kraftstoff, `price` das Feld des Preises in der Antwort.
- `prices`: welches Feld den Preis von `e5`, `e10`, `diesel` enthält. `price_scale` multipliziert Preise (Standard 1). `max_radius_km` (1–100). Eine Datei mit `prices` **oder** `price` ist eine Preisquelle: die Listen zeigen eine Preisspalte, das Offen-Zeichen und markieren die günstigste; eine Datei mit keinem von beiden listet nur Tankstellen (wie OpenStreetMap).

Die Antwort eines Anbieters wird fünf Minuten je Gebiet behalten. Bitte beachte die Bedingungen des Dienstes, auf den du eine Datei richtest.

Pakete aus Quellen (wie Plugins) für Anbieter können folgen; das Dateiformat bleibt gleich.
