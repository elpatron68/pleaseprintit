# PleasePrintit-API

🇬🇧 [English version](API.en.md)

Eine kleine HTTP-Schnittstelle, mit der andere Programme an PleasePrintit melden können. Der typische Einsatz: ein Skript am Drucker
setzt einen Auftrag auf „Gedruckt“ und übergibt den **gemessenen** Filamentverbrauch. So sieht der Freund die echten Kosten statt der Schätzung.

- Basispfad: `/api/v1/`
- Format: JSON hinein, JSON heraus (`Content-Type: application/json`)
- Anmeldung: ein Token im Header `Authorization`. Kein Cookie, keine Sitzung.
- Im Demo-Modus nicht verfügbar.

## Tokens

Die Werkstatt legt Tokens unter **Einstellungen → Vorschau & Slicer → Schnittstelle (API)** an.

- Gib dem Token einen Namen (z. B. `OpenSpoolMan`) und hake die nötigen Berechtigungen an.
- Der Token (`ppp_…`) wird **einmal** angezeigt. Kopiere ihn sofort. PleasePrintit speichert nur einen SHA-256-Fingerabdruck davon, ein verlorener Token lässt sich also nicht wieder auslesen, nur widerrufen und ersetzen.
- Die Liste zeigt, wann ein Token angelegt und zuletzt benutzt wurde. **Widerrufen** schaltet ihn sofort ab.
- Behandle ihn wie ein Passwort: HTTPS nutzen (`PUBLIC_URL`), nie in eine Adresse oder ein öffentliches Repository schreiben.

Bei jeder Anfrage mitschicken:

```
Authorization: Bearer ppp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Ein Token gibt nie Zugang zur Weboberfläche, zu Konten, Einstellungen oder Dateien. Er kann nur, was seine Berechtigungen erlauben.

### Berechtigungen (Scopes)

| Scope | Erlaubt |
|---|---|
| `orders:write` | Einen Auftrag auf `geplant` oder `gedruckt` setzen und gemessenen Verbrauch melden |

Weitere Berechtigungen können später dazukommen, ohne dass bestehende Tokens sich ändern.

## Status und Verbrauch melden

Zwei Adressen tun dasselbe. Sie unterscheiden sich nur darin, wie der Auftrag gefunden wird.

```
POST /api/v1/orders/{id}/status      Auftrag über die ID
POST /api/v1/orders/status           Auftrag über den G-code-Dateinamen („file“ im Body)
```

Body der Anfrage:

| Feld | Typ | Pflicht | Bedeutung |
|---|---|---|---|
| `status` | Text | ja | `geplant` (Druck gestartet) oder `gedruckt` (Druck fertig) |
| `file` | Text | nur ohne `{id}` | G-code-Dateiname des Auftrags. Trifft den einen Auftrag im Status `geplant` mit diesem Dateinamen |
| `used` | Liste | nein | Gemessener Verbrauch, siehe unten. Ersetzt alles, was zu diesem Auftrag vorher gemeldet wurde |

Jeder Eintrag in `used`:

| Feld | Typ | Pflicht | Bedeutung |
|---|---|---|---|
| `filament` | Text | ja | Filament-Sorte so, wie sie in PleasePrintit heißt, z. B. `PLA`. Der Preis wird ohne Beachtung der Groß- und Kleinschreibung zugeordnet |
| `color` | Text | nein | Farbname, der dem Freund angezeigt wird |
| `grams` | Zahl | ja | Verbrauchte Gramm, über 0 und höchstens 100000 |

Höchstens 20 Einträge.

Beispiel:

```bash
curl -X POST https://druck.example.de/api/v1/orders/42/status \
  -H "Authorization: Bearer $PPP_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "gedruckt",
       "used": [{"filament": "PLA", "color": "Schwarz", "grams": 31.4},
                {"filament": "PLA", "color": "Weiß", "grams": 12.1}]}'
```

Über den Dateinamen:

```bash
curl -X POST https://druck.example.de/api/v1/orders/status \
  -H "Authorization: Bearer $PPP_TOKEN" -H "Content-Type: application/json" \
  -d '{"file": "halter.gcode", "status": "gedruckt", "used": [{"filament": "PETG", "grams": 55}]}'
```

Python:

```python
import requests

r = requests.post(
    "https://druck.example.de/api/v1/orders/42/status",
    headers={"Authorization": f"Bearer {token}"},
    json={"status": "gedruckt", "used": [{"filament": "PLA", "color": "Schwarz", "grams": 31.4}]},
    timeout=10,
)
r.raise_for_status()
print(r.json())
```

Antwort `200`:

```json
{"id": 42, "status": "gedruckt",
 "used": [{"filament": "PLA", "color": "Schwarz", "grams": 31.4},
          {"filament": "PLA", "color": "Weiß", "grams": 12.1}]}
```

### Was dabei passiert

- Der Statuswechsel folgt denselben Regeln wie in der Weboberfläche. Ist der Preis noch nicht abgemacht oder im Vorab-Zahlen-Modus noch nicht bezahlt, wird er **mit `409` abgelehnt** und nichts ändert sich.
- Der Freund bekommt die übliche Statusmeldung (Mail, ntfy, Apprise oder Push, je nachdem, was er eingerichtet hat). Wurde `used` mitgeschickt, zeigt schon diese Meldung **gemessenes** Gewicht und gemessene Kosten.
- Mit gemessenem Verbrauch steht im Auftrag **Kosten (gemessen)** statt **Kosten (Schätzung)**. Die Kosten sind Gramm mal Preis pro kg des passenden Filaments (wie unter *Einstellungen → Filamente* eingetragen). Hat eines der Filamente keinen Preis, erscheinen keine Kosten.
- Ein schon festgelegter oder bezahlter Preis bleibt, wie er ist. Die Messwerte ändern nur, was als Kosten angezeigt wird.
- Derselbe Aufruf zweimal ändert nichts: Der Status bleibt, und `used` ersetzt die früheren Werte, statt sie zu addieren.
- Gesetzt werden können nur `geplant` und `gedruckt`. Ablehnen, Verschicken und Zustellen bleiben Handarbeit. Ein abgelehnter, verschickter oder zugestellter Auftrag lässt sich nicht ändern, ein gedruckter nicht zurück auf `geplant` setzen.

## Fehler

Fehler kommen als JSON: `{"error": "Text"}`. Der Text ist englisch und fürs Log gedacht, nicht für Endnutzer.

| Code | Bedeutung |
|---|---|
| `400` | Body ist kein JSON-Objekt, `status` oder `used` ist ungültig, oder weder `{id}` noch `file` wurde angegeben |
| `401` | Kein Token, ein falscher oder ein widerrufener |
| `403` | Dem Token fehlt die Berechtigung, oder der Demo-Modus ist an |
| `404` | Kein solcher Auftrag, oder kein geplanter Auftrag mit diesem `file` |
| `405` | Falsche HTTP-Methode für diese Adresse |
| `409` | Mehrere geplante Aufträge haben dasselbe `file` (dann die ID nehmen), der Auftrag ist schon abgelehnt, verschickt oder zugestellt, oder die Preis- und Zahlungsregeln verbieten die Änderung |

## Hinweise für Entwickler

- Nimm die ID, wenn du sie hast. `file` ist eine Erleichterung für Programme, die nur den G-code-Namen kennen, und findet nur Aufträge im Status `geplant`. Setze den Auftrag in PleasePrintit also auf „Geplant“, bevor der Druck startet.
- Anfragen werden nacheinander abgearbeitet. Halte die Wartezeit kurz und wiederhole nicht endlos: Ein `409` löst sich nicht von selbst.
- Die API braucht nicht den CSRF-Token der Formulare.
- Änderungen an dieser Seite und an der API stehen im [Änderungsprotokoll](../CHANGELOG.md).
