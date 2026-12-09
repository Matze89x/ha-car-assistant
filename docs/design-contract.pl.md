# Umowa projektowa

[🇬🇧 English](design-contract.md) · [🇩🇪 Deutsch](design-contract.de.md) · 🇵🇱 Polski

To, co zostaje takie samo w każdym wyglądzie, na każdej stronie i w każdym pakiecie – *tożsamość wizualna* i *wygląd firmowy* Car Assistant w jednym miejscu. Szczegóły budowania stron są w [podręczniku projektowym](design.pl.md); ta strona to obietnica: **na czym może polegać motyw, strona aplikacji i strona pakietu.** Testy dbają, żeby to było prawdą (`tests/test_design_contract.py`).

## 1. Tożsamość
| | |
|---|---|
| Nazwa i hasło | **Car Assistant** – **Drive · Log · Go** (w każdym języku, w grafikach wielkimi literami) |
| Kolory | czerwony `#e2001a` (akcent, logo), zielony `#4ade80` (ok, drugi koniec logo), ciemny `#0d1016` (tło) |
| Czcionki | Space Grotesk (tekst), Space Mono (liczby, tablice, kody) – hostowane lokalnie |
| Ikony | tylko Material Design Icons (`icons.py`), jedna ikona na funkcję |
| Logo | samochód w zaokrąglonym kwadracie z krawędzią od czerwieni do zieleni (`docs/logo.svg`) |
| Baner, logo dodatku | nazwa w jednej linii, pod nią **DRIVE · LOG · GO** od C do t nazwy, blok wyśrodkowany w pionie względem logo (`tools/make_banner.py` buduje oba) |
| Głos | krótko, przyjaźnie, bez żargonu; jedna główna akcja na stronę; tekst tylko tam, gdzie ikona nie wystarcza |

## 2. Zmienne (umowa dla motywów i pakietów)
Każdy wygląd – i każda strona, którą pokazuje pakiet (`kind: "frame"`, [wtyczki](plugins.pl.md)) – może polegać na tych własnościach niestandardowych:

| Grupa | Zmienne |
|---|---|
| Powierzchnie | `--bg` `--card` `--card2` `--line` `--line2` |
| Tekst | `--text` `--muted` `--dim` `--strong` |
| Akcent | `--accent` `--accent-rgb` `--accent-hi` `--accent-text` |
| Status | `--ok` `--soon` `--overdue` `--ok-rgb` `--soon-rgb` `--overdue-rgb` `--ok-bg` `--soon-bg` `--overdue-bg` |
| Szkło i przyciski | `--fg-rgb` `--glass` `--glass2` `--glass-b` `--btn-edge` `--btn-hi` |
| Kształt | `--r-s` `--r-m` `--r-l` (8 / 12 / 16 px) |
| Odstępy | `--sp-win` `--sp-edge` `--sp-col` `--sp-block` (wszystkie 14 px: JEDEN odstęp, starsze nazwy to ta sama wartość) |

Użyj `rgba(var(--fg-rgb), .07)` dla jasnej warstwy zamiast bieli albo czerni – jasne wyglądy odwracają `--fg-rgb`. Nigdy nie pisz koloru jako wartości hex wewnątrz reguły; pochodzi ze zmiennej.

## 3. Wyglądy (motywy)
Wygląd to jeden plik w `static/themes/<name>.css` z regułą `:root[data-theme="<name>"] { ... }`; ustawia tylko zmienne, które różnią się od ciemnej bazy (`default`). Jasny wygląd ustawia też `color-scheme: light`, powierzchnie, `--fg-rgb`, wartości szkła i kolory statusu. Co każdy wygląd musi zachować (testowane dla wszystkich):

- zmienne z sekcji 2 są obecne (z bazy albo z motywu),
- tekst na tle i na kartach: kontrast co najmniej **4,5 : 1**; to samo dla `--muted` i `--dim` (etykiety sekcji stoją na stronie, wskazówki i liczniki na kartach) oraz dla `--ok`, `--soon` i `--overdue` (to tekst plakietek),
- akcent na karcie: co najmniej **3 : 1** (to ikona albo wypełnienie; akcent jako *tekst* używa `--accent-ink`, który kolor wyglądu czyni czytelnym przy 4,5 : 1); `--accent-text` na `--accent`: co najmniej **3 : 1**.

Dostępne: *Klasyczna czerwień* (ciemny, domyślny) oraz *Jasny*, *Ciemny* i *Automatyczny* (podąża za urządzeniem), każdy z własnym kolorem – kolor to jedna wartość wybierana na kole kolorów (patrz podręcznik projektowy). Ustawienie wyglądu dla samochodu zastępuje ustawienie serwera. Własny plik motywu w folderze danych działa tak samo.

## 4. Komponenty (po jednej definicji)
| Komponent | Klasa | Reguła |
|---|---|---|
| Przycisk | `button`, `.button`, `.ghost-btn` | szkło, 44 px; `.small` 36 px; `.primary` (czerwone szkło) to jedna główna akcja strony, zadokowana po prawej; `.danger` to czerwony kontur |
| Przycisk z ikoną | `.icon-btn`, `.ib`, `.eq-i` | okrągły albo kwadratowy, zawsze z konturem; tekst zostaje dla czytników ekranu (`.sr`), bez podpowiedzi po najechaniu |
| Karta | `.card` | szkło, 18 px w środku, `--r-l`, 14 px między kartami |
| Karta wpisu | `.rec` w `.rec-grid` | data, tytuł, fakty, cienka linia i mały przycisk *Edytuj* zadokowany po prawej; dwie kolumny na szerokim ekranie, jedna na telefonie |
| Lista | `.rec-grid` + `.rec-month` | partia 10 / 25 / 50 / 100 kart (wybór osoby), następna partia ładuje się przy przewijaniu, nagłówek dla każdego okresu (Dziś, Wczoraj, Ten tydzień, Zeszły tydzień, potem miesiąc) |
| Nagłówek strony | `page_head()` | wstecz, ikona, tytuł, nazwa samochodu, akcje po prawej; ta sama wysokość na każdej stronie |
| Pola formularza | `input` `select` `textarea` | 48 px, tekst 16 px, rogi 8 px |
| Chip, plakietka | `.chip`, `.badge` | pigułki; `.ok` `.soon` `.overdue` tylko dla statusu |
| Przyciski przewodnika | `.step-nav` | *Wstecz* po lewej, jedna główna akcja po prawej, jedna linia |

## 5. Wzorce stron
- **Strona z listą** (książka serwisowa, części, paliwo, terminy ...): nagłówek z przyciskiem dodawania po prawej, pole wyszukiwania, karty pod nagłówkami okresów, następna partia przy przewijaniu.
- **Strona ustawień:** nagłówek, zakładki, karty z nagłówkiem (18 px) i wskazówką (14 px).
- **Krok przewodnika:** pasek kroków, nagłówek strony, wyjaśnienie jako kafelek informacyjny (stoi na siatce wierszy pod nim: jego symbol nad ich chipami, jego tekst tam, gdzie zaczynają się ich tytuły), wybory, `.step-nav`.
- **Strona pakietu** (`kind: "frame"`): zwykły nagłówek z wersją pakietu po prawej, pod nim własna strona pakietu, korzystająca z zestawu (`/frame-kit.css`), żeby pasowała do wyglądu.

## 6. Reguły, które obowiązują zawsze
Jasne przyciski, **jedna linia**; jedna główna akcja na stronę; ustawienia, które zmieniają coś widocznego, działają od razu (bez przycisku Zapisz); żadnego skryptu inline (CSP go zabrania); każdy tekst po angielsku i niemiecku; **przełączniki zawsze stoją na prawym końcu swojego wiersza, jak na iPhonie** (aplikacja rysuje każdy przełącznik; wtyczka nie może go przesunąć); wyłączona funkcja niczego nie pokazuje i niczego nie wywołuje.
