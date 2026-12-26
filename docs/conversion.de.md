# Werte umwandeln und in Kanäle legen

[🇬🇧 English](conversion.md) · 🇩🇪 Deutsch

[Plugin-Anleitung](plugin-guide.de.md) · [Alle Plugin-Schlüssel](plugins.de.md) · [Plugin-API](api.de.md)

Ein Gerät schickt einen Wert selten so, wie die App ihn braucht: `1580`, gemeint sind 15,8; eine Temperatur mit Versatz; Datenbytes als Hex; das Wort `ON`. Dein Plugin muss **nichts** umrechnen. Es schickt, was es gelesen hat, und der Administrator schreibt in der App eine kurze **Umwandlung**.

## Die Umwandlung
Ein Ausdruck in [Jinja](https://jinja.palletsprojects.com/en/stable/templates/#expressions), wie in Home Assistant, aber **ohne** die Klammern `{{ }}`. `value` ist das, was das Plugin geschickt hat. Das Ergebnis siehst du beim Tippen: *Rohdaten* (rein) und *Ausgabe*.

| Gesendet | Umwandlung | Ergebnis |
|---|---|---|
| `1580` | `value \| float / 100` | `15.8` |
| `130` | `value - 40` | `90` |
| `6851` | `value \| float / 10 - 273.15` | `411.95` |
| `7.4567` | `value \| float \| round(1)` | `7.5` |
| `"12,6"` | `value \| float` | `12.6` |
| `"148230 km"` | `value \| replace(" km", "") \| float` | `148230` |
| `1` | `value == 1` | `true` |
| `"ON"` | `value == "ON"` | `true` |
| `"unavailable"` | `value if value != "unavailable" else none` | wird weggelassen |
| `"0B B8"` | `value \| byte(1) * 256 + value \| byte(0)` | `3000` |
| `"04"` | `value \| bit(2)` | `true` |
| `"FF 38"` | `value \| signed(2) / 10` | `-20` |
| `"41 42 43"` | `value \| text` | `ABC` |

Eigene Filter für Datenbytes (ein Text wird als Hex gelesen): `byte(n)` (n vom Ende gezählt, 0 = das letzte), `bit(n)`, `signed(Bytes)`, `text`.

Gut zu wissen:

- Ein Filter (`|`) bindet stärker als `+ - * /`. Soll er auf alles wirken, setze Klammern: `(value - 40) | round(1)`.
- `none` oder ein leeres Ergebnis lässt den Wert weg. Ein Fehler auch; die Seite sagt, was nicht stimmt.
- Bei einem Objekt (Türen, Fenster, Reifen) wirkt der Ausdruck auf jedes Mitglied.
- `vin`, `measured_at`, `position` und `warnings` werden nie umgewandelt.
- Höchstens 200 Zeichen. Er läuft in einer Sandbox: keine Schleifen, keine Anweisungen, `*` und `%` nur mit Zahlen, kein `**`. Nur Administratoren schreiben Umwandlungen.
- Das Fenster *Beispiele anhängen* am Feld setzt einen Baustein hinter das, was schon da steht (mit Klammern, wo nötig).

## Wohin der Wert geht
**1. In einen Kanal der App.** Schicke ihn unter dem Namen des Kanals: `POST /api/v1/vehicles/<id>/data` mit `{"oil_temp_c": 6851}` (alle Kanäle: [api.de.md](api.de.md)). Die Umwandlung gehört zu diesem Kanal; sie wirkt **vor** den üblichen Prüfungen, es wird also nichts Unmögliches gespeichert. Du findest sie bei den *Rohdaten* des Plugins, und in der Zeile selbst, wenn deine Einstellungen eine haben. In einer Zeile mit Kanal schickt der Blitz-Knopf neben der Umwandlung das Ergebnis der gespeicherten Umwandlung für den letzten Rohwert sofort an den Kanal.

**2. In einen eigenen Wert.** Schicke ihn als freies Signal: `POST /api/v1/vehicles/<id>/signals` mit `{"signals": {"boost_pressure": 1580}}`. Eine eigene Zeile mit derselben id (und einem `value`-Feld `last`, siehe unten) zeigt in den Einstellungen Eingang und Ausgabe, und dein Plugin liest das umgewandelte Ergebnis mit `GET /api/v1/vehicles/<id>/rows`. Ein Signal selbst geht nie an Home Assistant weiter, nur die Kanäle. Eine Art von Namen ist anders: ein Signal mit genau dem Namen eines Kanals mit nur einem Wert (zum Beispiel `oil_temp_c`; nicht `odometer_km` oder `vin`) ist auch der Wert dieses Kanals ([api.de.md](api.de.md)) - außer es ist der Rohwert einer eigenen Zeile, die nicht mit diesem Kanal verbunden ist. Gib einem eigenen Wert also einen Namen, der kein Kanal ist.

## Die Person wählen lassen: eigene Zeilen
Der ganze Baustein, mit Startpaket und API-Aufrufen, ist der [Kanalbaukasten](channel-builder.de.md) - der empfohlene Einstieg.

Mit einer Einstellung vom Typ `items` legt die Person Zeilen an, benennt sie, wählt einen Kanal (oder keinen) und schreibt die Umwandlung:

```json
{"key": "my_values", "type": "items", "show_id": true,
 "custom": {"label": "My values", "icon": "tune",
  "fields": [
   {"key": "source", "type": "text", "label": "Source"},
   {"key": "target", "type": "interface", "single": true},
   {"key": "unit", "type": "text", "label": "Unit", "max_length": 12},
   {"key": "last", "type": "value", "label": ""}
  ]}}
```

- **Ein Kanal ist gewählt** (`target`): Dein Plugin schickt den Rohwert unter diesem Kanal (Weg 1). Die App reserviert den Kanal für dein Plugin auf diesem Auto; ein anderes Plugin sieht *Besetzt durch …*.
- **Kein Kanal:** Dein Plugin schickt den Rohwert als Signal, benannt wie die id der Zeile (Weg 2). Er bleibt in der Zeile, auch wenn die Zeilen-id der Name eines Kanals ist.

Alle Schlüssel der Zeilen (`catalog`, `show_id`, `label_from_channel`, `single`, `box`, `at`) stehen in [plugins.de.md](plugins.de.md#einstellungsseite).
