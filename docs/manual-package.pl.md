# Pakiet podręcznika

[🇬🇧 English](manual-package.md) · [🇩🇪 Deutsch](manual-package.de.md) · 🇵🇱 Polski

Oprócz plików PDF, EPUB i tekstowych instrukcję obsługi auta można zaimportować jako **pakiet**: plik zip ze zdjęciami stron, dzięki czemu strony wyglądają jak drukowana książka. *Instrukcja → Importuj instrukcję* (albo *Importuj ponownie*) przyjmuje go jak każdy inny plik.

## Najprostsza postać

Wystarczy zip, który zawiera **tylko ponumerowane obrazy stron**: `001.avif`, `002.avif`, ... na najwyższym poziomie, w jednym folderze lub w `p/`. Tytuł jest brany z nazwy pliku, przesunięcie stron wynosi 0 i jest jeden rozdział. `meta.json` i `index.json.gz` możesz dodać później dla rozdziałów, przesunięcia i wyszukiwania.

## Pełny układ

Zip może zawierać wszystko na najwyższym poziomie albo wewnątrz jednego folderu:

| Plik | Znaczenie |
|---|---|
| `meta.json` | opcjonalny (bez niego: tytuł z nazwy pliku, przesunięcie 0, jeden rozdział): `title`, `pages` (liczba stron), `offset` (wydrukowany numer strony + przesunięcie = strona pliku; okładka i strony początkowe są pierwsze), `chapters` |
| `p/001.avif` ... | wymagane (w `p/` albo, w prostej postaci, obok pozostałych plików): obrazy stron, jeden na stronę (AVIF, JPEG, PNG lub WebP, do 8 MB każdy; typ jest rozpoznawany z pliku, nie z nazwy) |
| `t/003.json.gz` ... | opcjonalne, jeden na stronę, która ma odwołania: `{"x": [[137, 120, 300, 380, 330], ...]}` – każdy wpis to `[wydrukowana strona, lewo, góra, prawo, dół]` odwołania, takiego jak „strona 137”, na obrazie, cztery wartości w **tysięcznych** szerokości i wysokości obrazu (0–1000). Czytnik kładzie nad nim obszar do dotknięcia: zawsze lekko czerwony, mocno po najechaniu, dotknięcie przeskakuje do tej strony (wydrukowana strona + przesunięcie). Inne klucze w pliku są ignorowane. |
| `index.json.gz` | opcjonalny: skompresowana gzip lista `[{"p": 1, "t": "tekst strony 1"}, ...]` – tekst każdej strony, używany do wyszukiwania i widoku *Tekst* |

`chapters` to drzewo: `[{"t": "Tytuł", "p": 10, "g": "Część", "c": [{"t": "Podrozdział", "p": 12}]}]` – `p` to strona pliku, `g` (opcjonalne, tylko na najwyższym poziomie) część, do której należy rozdział, `c` podrozdziały pod nim. Odwołania do stron w tekście („strona 137”) nazywają stronę **wydrukowaną**, więc aplikacja dodaje `offset`, żeby przeskoczyć do właściwego obrazu.

Najwyżej 3000 stron i 400 MB (po rozpakowaniu).

## Jak to jest przechowywane

Tekst, rozdziały i przesunięcie są w bazie danych; obrazy to pliki we własnym folderze danych auta. Obrazy są wydawane tylko zalogowanym osobom. Obie kopie zapasowe je zabierają: [kopia pojazdu](backup.pl.md) i kopia systemu. Nic nie jest nigdzie wysyłane. Instrukcje obsługi są zwykle chronione prawem autorskim: importuj tylko to, z czego wolno ci korzystać, i trzymaj pakiet dla siebie.

W czytniku *Obraz strony* i *Tekst* przełączają widok (wybór jest zapamiętywany dla osoby). Trafienia wyszukiwania są zaznaczone w tekście.
