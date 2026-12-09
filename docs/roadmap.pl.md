# Plan rozwoju

[🇬🇧 English](roadmap.md) · [🇩🇪 Deutsch](roadmap.de.md) · 🇵🇱 Polski

- Integracje pojazdów dla marek aut: logowanie kontem producenta, odczyt przebiegu, interwałów serwisowych, stanu zamków
- ✅ API wtyczek dla integracji i wtyczek ([api](api.pl.md)) z polami dla zapłonu, drzwi i okien, ciśnienia w oponach, pozycji, danych serwisowych i innych; *mapa połączeń* pokazuje każdy kanał, także otwarte
- ✅ Moduły społeczności: integracja przynosi własne strony, widżety i przypomnienia bez ruszania rdzenia ([integracje](integrations.pl.md))
- Dalej: więcej języków – język to jeden plik, patrz [Tłumaczenie](translating.pl.md)
- ✅ Jednostki i waluty: mile / km, galony / litry, mpg, psi i waluta każdego kraju (przechowywane w jednostkach bazowych, pokazywane w jednostkach z *Ustawienia → System → Region*)
- ✅ Powiadomienia na użytkownika i na auto: własna usługa powiadomień, zdarzenia wybierane dla każdego auta, web push na stronie https
- ✅ Ustawienia na trzech poziomach (Użytkownik, Samochód, System), aplikacja internetowa dla każdego auta, strona kosztów i analiza przejazdów
- ✅ Dostęp MCP: Claude może czytać – a jeśli pozwolisz, uzupełniać lub poprawiać – twoje wpisy ([dostęp MCP](mcp.pl.md))
- Beta (0.5.x): społeczność testuje; poprawki i ulepszenia są łączone w wersje (patrz [Utrzymanie](maintaining.pl.md))
- ✅ Przypomnienia z integracji (dodatek do paliwa) i Kodowanie jako strony integracji
- ✅ Każda strona podąża za księgą wyglądu, zmierzona w prawdziwej przeglądarce: wyrównanie z listą *Więcej*, etykiety sekcji, przyciski (jedna linia, jedna wysokość, jedno główne działanie), obszary dotyku, nazwy i etykiety; temperatury podążają za systemem jednostek (°C / °F)
- ✅ Strony auta w stylu oryginału: dowód pojazdu z wyposażeniem, przejazdy z licznikami km i kartami przejazdów, paliwo ze stacjami, opony, konserwacja, modyfikacje, instrukcja (import / wyszukiwanie / eksport EPUB), dzienniki wtyczek, plany przypomnień (plan dodatków), Kodowanie jako zwijane wiersze
- ✅ Punkty ładowania w pobliżu auta dla aut elektrycznych (OpenStreetMap, Open Charge Map z własnym kluczem, własne pliki JSON – [Dostawcy punktów ładowania](charge-providers.pl.md)); koszt wolnego ładowania w domu z twojej ceny za kWh
- ✅ Jeden przycisk *Rozpocznij trasę* wszędzie tam, gdzie aplikacja wskazuje miejsce, otwierający aplikację nawigacyjną, którą wybiera każda osoba; wtyczki auta elektrycznego w jego dowodzie pojazdu (wyszukiwanie ładowania z nich korzysta); terminy jako pliki kalendarza i opcjonalny kalendarz do subskrypcji
- ✅ Wtyczki z usługą mogą czytać pliki swojego pakietu, tylko do odczytu (`CA_FILES_DIR`), plik można ukryć przed pobraniami, a pakiet zainstalowany bez źródła można powiązać ze źródłem, które oferuje jego wersję ([Wtyczki](plugins.pl.md), [Źródła](sources.pl.md))
- Dalej: więcej integracji dla marek aut; pakiet krajowy dla rejestrów punktów ładowania; dostępność na żywo dla kraju
