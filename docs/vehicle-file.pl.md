# Plik pojazdu (przeniesienie auta z innego systemu)

[🇬🇧 English](vehicle-file.md) · [🇩🇪 Deutsch](vehicle-file.de.md) · 🇵🇱 Polski

**Plik pojazdu** to zip, który tworzy *Ustawienia → Samochód → Kopia zapasowa i zarządzanie* (patrz [backup.md](backup.pl.md)). Ten sam format to sposób na przeniesienie auta z dowolnego innego programu lub arkusza: zbuduj zip, potem *Pojazdy → Przywróć pojazd*. Auto pojawia się jako nowe i wygląda tak, jakbyś wszystko wpisał ręcznie.

## Co trafia do zipa
- `vehicle.json` – wymagany. Wszystko inne jest opcjonalne.
- `files/explorer/<id>` – bajty plików strony Pliki (`file_items`; format 3). Starszy plik może zamiast tego zawierać `files/documents/<id><rozszerzenie>` – pliki z `documents` – które wracają jako pliki folderu *Dokumenty*.
- Niepotrzebne przy imporcie: zdjęcia i filmy (dodaj je w aplikacji), tokeny połączenia, integracje i wtyczki, ustawienia.

## `vehicle.json`
```
{"app": "carassistant", "kind": "vehicle", "format": 1,
  "vehicle": {"name": "Example", "fuel_type": "diesel", ...},
  "tables": {"fuel": [{...}, ...], "service": [...], "trips": [...], "trip_points": [...]}}
```

- `app` musi być `carassistant`, `kind` `vehicle`, `format` `1`, `2` lub `3` (aplikacja odrzuca tylko numer *wyższy* niż ten, który zna; format 3 to to, co Car Assistant tworzy teraz: dodaje pliki strony Pliki, format 2 opcjonalne tabele, skąd pochodził każdy pakiet i blok `secrets.enc` – dla pliku z innego programu wystarczy `1`).
- Pola, które pominiesz, dostają wartość domyślną; pola, których aplikacja nie zna, są ignorowane. Nigdy nie pisz `id`, `vehicle_id`, `slug`, `uid`, `media_id` ani `photo_id` auta – tworzy je aplikacja (`id` przejazdu jest potrzebne tylko po to, żeby jego `trip_points` mogły na niego wskazywać).
- **Zawsze jednostki bazowe:** kilometry, litry (kWh dla auta elektrycznego), pieniądze jako zwykła liczba, ciśnienie w oponach w barach, temperatury w °C. Aplikacja pokazuje je w jednostkach z *Ustawienia → System → Region*.
- **Daty** `YYYY-MM-DD`, **godziny** `HH:MM`, tak/nie jako `0` / `1`.
- Nie wpisuj do tekstu niczego, czego nie chciałbyś widzieć w aplikacji: jest pokazywany dokładnie tak, jak został napisany.

## Tabele
| Tabela | Pola (`!` = wymagane) |
|---|---|
| `odometer` | `date!` `odometer_km!` `source!` (dowolny tekst, np. `import`) |
| `fuel` | `date!` `odometer_km` `amount` (litry, kWh dla elektrycznego) `price_per_unit` `price_total` `full_tank!` (0/1) `station` `notes` |
| `service` | `date!` `odometer_km` `title!` `workshop` `cost` `notes` |
| `appointments` | `kind!` (`inspection`, `service`, `other`) `title!` `due_date!` `month_only!` (0/1) `notes` `done!` (0/1) |
| `tasks` | `title!` `interval_km` `interval_months` `keywords` `last_date` `last_km` `muted!` (0/1) `notes` |
| `tires` | `name!` `season!` (`summer`, `winter`, `allseason`) `size` `dot` `storage` `rear_name` `rear_size` `mounted!` (0/1) `mounted_date` `mounted_km` `notes` |
| `tire_pressure` | `season!` (`summer`, `winter`, `allseason`) `front_bar` `rear_bar` `load_front_bar` `load_rear_bar` – zalecane ciśnienie w oponach (bar) na sezon, normalne i przy pełnym obciążeniu |
| `mods` | `date!` `odometer_km` `title!` `cost` `notes` |
| `parts` | `date!` `name!` `part_number` `manufacturer` `shop` `quantity` `cost` `installed!` (0/1) `installed_km` `notes` |
| `counters` | `name!` `kind!` (`tax`, `business`, `private`, `other`) `start_date!` `start_km!` `end_date` `end_km` `notes` |
| `trips` | `date!` `start_time` `end_time` `start_km` `end_km` `start_place` `end_place` `category!` (`private`, `business`, `commute`) `purpose` `source!` `distance_km`; trasa trafia do `trip_points` (`trip_id!` = `id` przejazdu, `seq!`, `lat!`, `lon!`, `ts`) |
| `documents` | dokumenty, które czekają na zaksięgowanie (i faktury ze starszego pliku): `category!` `title!` `filename!` `mime` `size` `file_id` (`id` jego wpisu w `file_items`) – plik starszego formatu trafia do `files/documents/<id><rozszerzenie>` |
| `file_folders`, `file_items` | strona Pliki (format 3): foldery `id!` `parent_id` `name!`; pliki `id!` `folder_id` `name!` `size` `sha256` – bajty trafiają do `files/explorer/<id>`; `with_files` w `vehicle.json` mówi, czy przyszły razem |
| `equipment` | `category!` (jedna z `comfort`, `seats`, `controls`, `lights`, `packages`, `interior`, `wheels`, `tech`, `exterior`, `media`, `assist`, `roof`) `title!` `code` `status!` (`series`, `option`, `retrofit`, `missing`) `note` `sort` |
| `manuals`, `manual_chapters`, `manual_pages` | instrukcja obsługi: jeden wiersz `manuals` (`title`, `source_name`, `pages`, `page_offset`, `images`), jej rozdziały (`grp`, `title`, `page`, `sort`, `depth`) i tekst każdej strony (`page`, `text`); obrazy stron trafiają do `files/manual/<NNNN>.<avif/jpg/png/webp>` |

`vehicle` (samo auto): `name!` `fuel_type!` (`petrol`, `diesel`, `lpg`, `cng`, `hybrid`, `electric`) oraz dowolne z `make` `model` `variant` `year` `plate` `vin` `tank_l` `color` `notes` `build_date` `first_reg` `model_type` `engine` `power_kw` `displacement_ccm` `drivetrain` `transmission` `body_type` `engine_code` `gearbox_code` `battery` `battery_kwh` `paint_code` `hsn` `tsn` `key_numbers` `oil_spec` `oil_l` `seats` `gross_weight_kg`.

## Wskazówki do dobrego importu
- Wystarczy jedna linia **odometer** na znany odczyt; najwyższa wartość to przebieg auta. Linie paliwa, serwisu i przejazdów z `odometer_km` także pomagają wykresom.
- Paliwo: gdy ilość lub cena całkowita jest nieznana, pomiń pole – nigdy nie wpisuj `0`. Oznaczaj `full_tank` 1 tylko prawdziwe pełne zbiorniki (spalanie jest liczone między pełnymi zbiornikami).
- **Zadania** konserwacyjne potrzebują `title` i interwału (`interval_km` i/lub `interval_months`); `last_date`/`last_km` mówią aplikacji, kiedy zrobiono to ostatnio, więc może powiedzieć, kiedy to wypada.
- Sprawdź wynik: otwórz auto, obejrzyj listy i *Raport*; usuń auto z powrotem, jeśli coś jest nie tak, i zbuduj plik od nowa.

## Przykład
[`docs/examples/make_vehicle_file.py`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/make_vehicle_file.py) zapisuje mały poprawny plik, używając tylko biblioteki standardowej Pythona.
