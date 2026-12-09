# Przykłady

[🇬🇧 English](README.md) · [🇩🇪 Deutsch](README.de.md) · 🇵🇱 Polski

Małe, kompletne punkty wyjścia. Skopiuj jeden, zmień nazwy i zbuduj własny. Jak części do siebie pasują, pokazuje [architecture.pl.md](../architecture.pl.md).

| Przykład | Co pokazuje | Czytaj |
|---|---|---|
| [push_data.py](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py) | **Skrypt wtyczki**: odczytuje wartości (zastąp `read_car()`) i wysyła je jednym żądaniem HTTP. Tylko biblioteka standardowa. | [API wtyczek](../api.pl.md) |
| [sdk/carassistant_sdk.py](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/sdk/carassistant_sdk.py) | **Biblioteka pomocnicza** usługi wtyczki, jeden plik, tylko biblioteka standardowa: ustawienia, mały klient WWW z sesjami, API wtyczek, ścieżki, pętla główna. `tools/new_plugin.py` kopiuje ją obok twojego `main.py`. | [Zacznij tutaj](../start-here.pl.md) |
| [echo-service/](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/echo-service) | **Wtyczka z usługą**: własny mały program, który odpowiada na ścieżce (`/echo/ping`), z jednym ustawieniem. | [Wtyczki](../plugins.pl.md#wtyczki-z-usługą) |
| [example-stations/](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/example-stations) | **Integracja bez kodu**: strona z polami z typami, którą Car Assistant rysuje i zapisuje dla każdego samochodu. | [Integracje](../integrations.pl.md) |
| [home-assistant/](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/home-assistant) | **Wtyczka bez kodu i bez usługi**, która wprowadza encje Home Assistant do samochodu: cała strona ustawień pochodzi z jednego klucza, `bridge`. | [Wtyczka Home Assistant](../home-assistant.pl.md) |
| [make_vehicle_file.py](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/make_vehicle_file.py) | Zapisuje **plik pojazdu**, żeby przenieść samochód z innego programu. | [Plik pojazdu](../vehicle-file.pl.md) |

Sprawdź pakiet, zanim go udostępnisz: `python tools/check_plugin.py <folder>`. Wszystko tutaj używa wartości neutralnych (`car.example.com`, `Example`); test dba o to, żeby te przykłady były czytelne dla aplikacji.
