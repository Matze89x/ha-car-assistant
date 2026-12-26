"""The words of the zoomable connection map (linkmap_zoom.py) in the languages beyond English and German. A channel is named like everywhere in the app
(``addons.channel_label``); here is what that does not cover: the interfaces with their explanation, and the few channel names that are too short to
stand alone on the map (a wallbox's "mode", "fault" ...). A new channel or interface is checked by tests/test_linkmap_zoom_names.py."""

from __future__ import annotations

FIELDS: dict[str, dict[str, str]] = {
    "pl": {
        "charge_mode": "Tryb ładowania",
        "charge_fault": "Usterka wallboxa",
        "charge_voltage_v": "Napięcie ładowania",
        "charge_current_a": "Prąd ładowania",
        "charge_current_limit_a": "Limit prądu ładowania",
    },
    "fr": {
        "charge_mode": "Mode de charge",
        "charge_fault": "Défaut de la borne",
        "charge_voltage_v": "Tension de charge",
        "charge_current_a": "Courant de charge",
        "charge_current_limit_a": "Limite du courant de charge",
    },
}

# interface -> (label, explanation)
INTERFACES: dict[str, dict[str, tuple[str, str]]] = {
    "pl": {
        "data": ("Odczyt danych", "GET /data: wtyczka odczytuje to, co aplikacja wie o samochodzie (te same wartości co na pulpicie)."),
        "events": (
            "Zdarzenia",
            "POST /events: komunikaty samochodu (alarm, koniec ładowania ...), z których aplikacja robi powiadomienia; GET /events odczytuje, co tam jest.",
        ),
        "track": (
            "Ślad trasy",
            "POST /track: pozycje z czasem podczas jazdy - aplikacja tworzy z nich przejazd (dystans, czas, prędkość, trasa); GET /track odczytuje je z powrotem.",
        ),
        "trip-summary": (
            "Podsumowanie przejazdu",
            "POST /trip-summary: co komputer pokładowy mówi o zakończonym przejeździe (zużycie, średnia prędkość, czas); trafia to do przejazdu, który wtedy się skończył i którego długość pasuje.",
        ),
        "refuel": (
            "Tankowanie",
            "POST /refuel: tankowanie, które zauważyła wtyczka (ilość, cena, miejsce); staje się wpisem w dzienniku paliwa - bez ilości jako wpis niedokończony.",
        ),
        "scan": (
            "Skan diagnostyczny",
            "POST /scan: raport ze skanu sterowników (ich kody błędów, kilka wartości na żywo); aplikacja go zachowuje i porównuje z poprzednim. GET /scans odczytuje je z powrotem.",
        ),
        "signals": ("Odczyt wolnych sygnałów", "GET /signals: wtyczka odczytuje wolne wartości, które wcześniej zapisała."),
        "rows": (
            "Surowe wartości wierszy",
            "POST /rows: surowe wartości własnych wierszy wtyczki; aplikacja trzyma je przy wierszu i przelicza. GET /rows odczytuje wiersze.",
        ),
        "signals.*": (
            "Wolne sygnały",
            "POST /signals: wartości, które ma tylko ten samochód (dowolna nazwa): aplikacja je przechowuje i pokazuje na stronie Debug.",
        ),
        "logs": ("Wiersze logów", "POST /logs: protokół wtyczki, widoczny w menu Więcej, Dane logów, na jej karcie."),
        "plugin-settings": (
            "Ustawienia wtyczki",
            "GET / PUT /plugin-settings: wtyczka odczytuje swoje ustawienia i może zmieniać te oznaczone jako zapisywalne.",
        ),
        "control": (
            "Czego chce aplikacja",
            "GET /control: czego aplikacja wymaga od wtyczki (przełącznik debugowania, odstęp między raportami).",
        ),
        "vehicles": ("Lista pojazdów", "GET /vehicles: samochody, z których ta wtyczka może korzystać."),
    },
    "fr": {
        "data": (
            "Lire les données",
            "GET /data : le plugin lit ce que l'application sait de la voiture (les mêmes valeurs que sur le tableau de bord).",
        ),
        "events": (
            "Événements",
            "POST /events : les messages de la voiture (une alarme, une fin de charge ...) dont l'application fait des notifications ; GET /events lit ce qui s'y trouve.",
        ),
        "track": (
            "Trace",
            "POST /track : des positions horodatées pendant que la voiture roule - l'application en fait un trajet (distance, durée, vitesse, itinéraire) ; GET /track les relit.",
        ),
        "trip-summary": (
            "Résumé du trajet",
            "POST /trip-summary : ce que l'ordinateur de bord dit d'un trajet terminé (consommation, vitesse moyenne, durée) ; c'est rattaché au trajet qui s'est terminé alors et dont la longueur correspond.",
        ),
        "refuel": (
            "Plein",
            "POST /refuel : un plein vu par le plugin (quantité, prix, lieu) ; il devient une entrée du carnet de carburant - sans quantité, une entrée inachevée.",
        ),
        "scan": (
            "Analyse de diagnostic",
            "POST /scan : le rapport d'une analyse des calculateurs (leurs codes défaut, quelques valeurs en direct) ; l'application le garde et le compare au précédent. GET /scans les relit.",
        ),
        "signals": ("Lire les signaux libres", "GET /signals : le plugin lit les valeurs libres qu'il a enregistrées auparavant."),
        "rows": (
            "Valeurs brutes des lignes",
            "POST /rows : les valeurs brutes des lignes du plugin ; l'application les garde par ligne et les convertit. GET /rows relit les lignes.",
        ),
        "signals.*": (
            "Signaux libres",
            "POST /signals : des valeurs que seule cette voiture possède (tout nom) : l'application les garde et les affiche sur la page Debug.",
        ),
        "logs": ("Lignes de journal", "POST /logs : le journal du plugin, affiché sous Plus, Journaux, dans son onglet."),
        "plugin-settings": (
            "Réglages du plugin",
            "GET / PUT /plugin-settings : le plugin lit ses réglages et peut modifier ceux marqués comme modifiables.",
        ),
        "control": (
            "Ce que demande l'application",
            "GET /control : ce que l'application demande au plugin (l'interrupteur de débogage, l'intervalle entre deux rapports).",
        ),
        "vehicles": ("Liste des véhicules", "GET /vehicles : les voitures que ce plugin peut utiliser."),
    },
}
