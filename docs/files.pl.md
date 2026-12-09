# Pliki

[🇬🇧 English](files.md) · [🇩🇪 Deutsch](files.de.md) · 🇵🇱 Polski

**Pliki** to folder auta: każdy plik, który do niego należy, w folderach, które tworzysz sam – dokumenty, zdjęcia, teksty, dzienniki i skany narzędzia diagnostycznego, faktury, cokolwiek. To karta wpisu **Dokumenty** w *Więcej* (obok instrukcji obsługi) i działa jak menedżer plików na komputerze.

## Dodaj coś

- **Prześlij** (okrągły przycisk w nagłówku strony) przyjmuje każdy rodzaj pliku, kilka naraz. Na **telefonie** ten sam przycisk oferuje twoją bibliotekę zdjęć, *Zrób zdjęcie lub nagraj film* i aplikację Pliki.
- **Zrób zdjęcie** (przycisk aparatu, na telefonach i tabletach) od razu otwiera aparat; zdjęcie jest zapisane jako *Zdjęcie 2026-12-01 10-15-30.jpg* – nazwa z dniem i godziną – w otwartym folderze.
- **Upuść pliki** na stronę z komputera. Upuszczony **folder** zachowuje swój kształt: jego foldery są tworzone, a pliki trafiają tam, gdzie były.
- Nazwa, która już istnieje, nie jest nadpisywana: nowy plik dostaje nazwę *nazwa (2).rozszerzenie*.
- Jeden plik może mieć do 500 MB; przesyłanie, które zapełniłoby dysk, jest odrzucane (zawsze zostaje wolne 256 MB).

## Foldery i kolejność

*Nowy folder* tworzy folder wewnątrz otwartego; ścieżka nad listą wraca (długa ścieżka przewija się na boki). Najpierw idą foldery, potem pliki, każde według nazwy.

- **Zmiana nazwy, przenoszenie, usuwanie:** na szerokim ekranie każdy wiersz ma własne przyciski (pobierz, zmień nazwę, przenieś, usuń); na telefonie trzy kropki otwierają te same wybory. Zaznacz wiersze, żeby pojawił się pasek nad listą – *Jako zip*, *Przenieś do*, *Zmień nazwę* (jeden wiersz) i *Usuń*. Kliknięcie prawym przyciskiem wiersza też otwiera wybory.
- **Przenoszenie** przeciągnięciem wiersza na folder (albo na część ścieżki) lub przez *Przenieś do*, które wymienia każdy folder. Folder nigdy nie trafia do samego siebie.
- **Usuwanie** najpierw pyta; folder jest usuwany razem ze wszystkim, co w nim jest.
- Nazwa nie ma znaków `/ \ : * ? " < > |` (zamieniają się w `_`), a folder ma co najwyżej 12 poziomów głębokości.

## Otwieranie i pobieranie

Kliknięcie pliku otwiera go **w aplikacji** – nigdy jej nie opuszczasz: obrazy (także zdjęcia HEIC z iPhone'a, tam gdzie przeglądarka potrafi je pokazać), PDF, zwykły tekst (dziennik albo CSV; strona kodowa Windows używana przez narzędzia diagnostyczne jest rozumiana), wideo i dźwięk. Strzałki (albo klawisze strzałek, albo przesunięcie palcem) przechodzą do pliku przed i po. Wszystko inne pokazuje kartę z pobraniem. Przycisk **Pobierz** jest zawsze w nagłówku przeglądarki; obok niego jest *Otwórz w nowej karcie*.

Na iPhonie PDF nie może być pokazany wewnątrz strony (pokazałaby się tylko pierwsza strona), więc tam przeglądarka oferuje *Otwórz w nowej karcie* i *Pobierz*.

Plik **nigdy nie jest uruchamiany** przez aplikację: przeglądarka pokazuje tylko obrazy, PDF, zwykły tekst, wideo i dźwięk; strona internetowa, grafika wektorowa czy cokolwiek innego jest zawsze pobraniem, więc wgrany plik nie może nic zrobić w aplikacji.

## Zip

Zaznacz wiersze i naciśnij *Jako zip* albo użyj przycisku pobierania w wierszu folderu: zip jest tworzony w trakcie wysyłania (bez kopii na dysku), więc działa nawet auto z gigabajtami. Zaznacz *wszystkie*, żeby dostać wszystko z auta.

## Kto to widzi

Pliki należą do **auta**, nie do osoby: każdy, kto może otworzyć auto, widzi i zmienia te same pliki, tak jak resztę jego danych. Nie ma linków do udostępniania – plik może otworzyć tylko ktoś zalogowany (albo przychodzący przez Home Assistant). Własne foldery na osobę mogą przyjść później wraz z poziomem użytkownika.

## Kopia zapasowa

Kopia auta (*Ustawienia → Samochód → Kopia zapasowa i zarządzanie*) zabiera pliki ze sobą – przełącznik *Dołącz pliki* wyłącza to dla małej kopii. Auto, którego pliki są większe, niż może być plik kopii (500 MB), trzeba zabezpieczyć bez nich: pobierz je zamiast tego jako zip z tej strony. Przywrócenie kopii **bez** plików nigdy nie rusza plików, które tam są. Pliki leżą także w folderze danych dodatku, więc kopia zapasowa Home Assistant je zawiera (patrz [kopie zapasowe](backup.pl.md)).

## Co się stało ze stroną Dokumenty

Strony *Dokumenty* już nie ma. Przy aktualizacji każdy plik, który tam był – ubezpieczenie, dowód rejestracyjny, faktury – trafił do folderu **Dokumenty** tutaj (dokument z własnym tytułem zachowuje ten tytuł jako nazwę pliku). **Faktury** pozostają osobną funkcją: *Koszty → Koszty stałe* czyta je i księguje jako koszty; ich pliki leżą także w folderze **Dokumenty**. Daty i notatki pozostałych dokumentów są zachowane w bazie danych, ale nic ich już nie pokazuje.
