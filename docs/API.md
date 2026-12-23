# PleasePrintit-API

🇬🇧 [English version](API.en.md)

Eine kleine HTTP-Schnittstelle, mit der andere Programme mit PleasePrintit sprechen können. Typische Einsätze:

- Ein Skript am Drucker meldet „Druck läuft“, „fehlgeschlagen“ oder „Gedruckt“ und übergibt den **gemessenen** Filamentverbrauch. So sieht der Freund die echten Kosten statt der Schätzung.
- Ein Programm, das dein Filament führt, liest den gesamten Verbrauch, auch den der Fehldrucke.
- Ein Bot (Chat, Webseite) legt Aufträge an.
- Home Assistant, n8n und Co. bekommen per **Webhook** Bescheid, sobald etwas passiert.

- Basispfad: `/api/v1/`
- Format: JSON hinein, JSON heraus (`Content-Type: application/json`)
- Anmeldung: ein Token im Header `Authorization`. Kein Cookie, keine Sitzung.
- Zeitpunkte: ISO 8601 in der Ortszeit des Servers ohne Zeitzone, z. B. `2026-12-23T14:18`.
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
| `orders:read` | Aufträge und den gesamten Verbrauch lesen (`GET`) |
| `orders:write` | Den Stand eines Auftrags melden (`geplant`, `druckt`, `fehlgeschlagen`, `gedruckt`) und gemessenen Verbrauch übergeben |
| `orders:create` | Aufträge anlegen, für einen Freund oder für die Werkstatt. Beim Anlegen eines Tokens ist sie **nicht** vorangehakt |

Ein Programm bekommt am besten genau die Scopes, die es braucht. Ein Webhook braucht keinen Token (siehe unten).

## Der Auftrag

Alle Adressen, die einen Auftrag zurückgeben, liefern dieses Objekt:

```json
{"id": 42, "title": "Halter", "url": "https://example.org/halter", "status": "geplant",
 "user": "ben", "filament": "PLA", "color": "Rot", "qty": 2, "print_file": "halter.gcode",
 "note": "Bitte erst nächste Woche", "created": "2026-12-23T14:18",
 "print_state": "fehlgeschlagen", "print_state_at": "2026-12-23T15:02", "print_note": "Spaghetti",
 "used": [{"filament": "PLA", "color": "Rot", "grams": 30.0}],
 "wasted": [{"filament": "PLA", "color": "Rot", "grams": 20.0}]}
```

| Feld | Bedeutung |
|---|---|
| `status` | `neu`, `geplant`, `gedruckt`, `abholung`, `abgeholt`, `unterwegs`, `zugestellt` oder `abgelehnt` |
| `user` | Benutzername des Freundes, `null` bei Aufträgen der Werkstatt |
| `url` | Link des Auftrags, `null` bei Platzhaltern und hochgeladenen Dateien |
| `note` | Hinweis, den der Freund für die Werkstatt hinterlassen hat |
| `print_state` | `druckt`, `fehlgeschlagen` oder `null`. Gilt nur im aktuellen Status und verschwindet beim nächsten Statuswechsel |
| `used` | Gemessener Verbrauch des guten Drucks. Das wird dem Freund berechnet |
| `wasted` | Verbrauch von Fehldrucken. Das wird dem Freund **nie** berechnet, zählt aber in der Statistik |

Bewusst nie enthalten: E-Mail-Adressen, die interne Notiz der Werkstatt, Zahlungen und Preise.

## Lesen

```
GET /api/v1/orders              Liste, älteste zuerst
GET /api/v1/orders/{id}         ein Auftrag
GET /api/v1/usage               der gesamte gemessene Verbrauch
```

Alle drei brauchen `orders:read`.

`GET /orders` nimmt diese Angaben in der Adresse:

| Angabe | Bedeutung |
|---|---|
| `status` | Nur Aufträge in diesem Status, z. B. `?status=geplant` |
| `limit` | 1 bis 200, Standard 50 |
| `after` | Nur Aufträge mit einer größeren ID. Für die nächste Seite die letzte ID der vorigen nehmen |

Antwort: `{"orders": [ … ]}`

`GET /usage` ist für Programme, die das Filament führen. Jede Zeile ist ein Verbrauch:

```json
{"usage": [{"id": 7, "order_id": 42, "filament": "PLA", "color": "Rot", "grams": 20.0, "failed": true, "at": "2026-12-23T15:02"}]}
```

`limit` (1 bis 500, Standard 100) und `after` (größere Zeilen-`id`) funktionieren wie oben. Wird der Verbrauch eines Auftrags später neu gemeldet, entstehen neue Zeilen. Maßgeblich ist je Auftrag der Stand von `GET /orders/{id}`.

## Status und Verbrauch melden

Zwei Adressen tun dasselbe. Sie unterscheiden sich nur darin, wie der Auftrag gefunden wird.

```
POST /api/v1/orders/{id}/status      Auftrag über die ID
POST /api/v1/orders/status           Auftrag über den G-code-Dateinamen („file“ im Body)
```

Beide brauchen `orders:write`. Body der Anfrage:

| Feld | Typ | Pflicht | Bedeutung |
|---|---|---|---|
| `status` | Text | ja | `geplant`, `druckt` (Druck läuft), `fehlgeschlagen` (Druck missglückt) oder `gedruckt` (fertig) |
| `file` | Text | nur ohne `{id}` | G-code-Dateiname des Auftrags. Trifft den einen Auftrag im Status `geplant` mit diesem Dateinamen |
| `used` | Liste | nein | Gemessener Verbrauch, siehe unten. Nicht bei `druckt` |
| `reason` | Text | nein | Nur bei `fehlgeschlagen`: was schiefging, höchstens 300 Zeichen |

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

Antwort `200`: der [Auftrag](#der-auftrag) nach der Änderung.

### Was dabei passiert

- **`geplant` und `gedruckt`** ändern den Status des Auftrags. Das folgt denselben Regeln wie in der Weboberfläche: Ist der Preis noch nicht abgemacht oder im Vorab-Zahlen-Modus noch nicht bezahlt, wird die Änderung **mit `409` abgelehnt** und nichts ändert sich. Der Freund bekommt die übliche Statusmeldung (Mail, ntfy, Apprise oder Push, je nachdem, was er eingerichtet hat). Wurde `used` mitgeschickt, zeigt schon diese Meldung **gemessenes** Gewicht und gemessene Kosten.
- **`druckt` und `fehlgeschlagen`** ändern den Status nicht, der Auftrag bleibt `geplant`. Sie setzen nur den Druckstand (`print_state`), den Freund und Werkstatt im Auftrag sehen. Steht der Auftrag noch auf `neu`, wird er dabei zuerst auf `geplant` gesetzt. Bei `fehlgeschlagen` bekommt die Werkstatt eine Meldung mit dem `reason`. `gedruckt` oder jeder andere Statuswechsel löscht den Druckstand wieder.
- **Verbrauch bei `geplant` und `gedruckt`:** `used` ersetzt, was für den guten Druck vorher gemeldet wurde, und wird dem Freund berechnet. Mit gemessenem Verbrauch steht im Auftrag **Kosten (gemessen)** statt **Kosten (Schätzung)**. Die Kosten sind Gramm mal Preis pro kg des passenden Filaments (wie unter *Einstellungen → Filamente* eingetragen). Hat eines der Filamente keinen Preis, erscheinen keine Kosten.
- **Verbrauch bei `fehlgeschlagen`:** `used` wird **angehängt**, jeder missglückte Versuch verbraucht für sich. Er kommt nie in die Kosten des Freundes, erscheint aber unter `wasted`, in der Statistik der Werkstatt und in `GET /usage`.
- Ein schon festgelegter oder bezahlter Preis bleibt, wie er ist. Die Messwerte ändern nur, was als Kosten angezeigt wird.
- Derselbe Aufruf mit `gedruckt` zweimal ändert nichts. Wiederholst du `fehlgeschlagen` mit `used`, wird der Verbrauch ein zweites Mal gezählt.
- Ablehnen, Abholen, Verschicken und Zustellen bleiben Handarbeit. Ein abgelehnter, zur Abholung angebotener, abgeholter, verschickter oder zugestellter Auftrag lässt sich nicht ändern, ein gedruckter nicht zurück auf `geplant`, `druckt` oder `fehlgeschlagen` setzen.

## Aufträge anlegen

```
POST /api/v1/orders
```

Braucht `orders:create`. Es gelten dieselben Regeln wie im Formular: Filament und Farbe müssen es geben und vorrätig sein, das Kontingent offener Aufträge des Freundes zählt, und die Werkstatt bekommt ihre Meldung für neue Wünsche. Nur per Link, Dateien lädt man weiter im Browser hoch.

| Feld | Typ | Pflicht | Bedeutung |
|---|---|---|---|
| `url` | Text | nein | Link zum Modell (`http://` oder `https://`). Titel und Bild holt PleasePrintit wie im Formular |
| `title` | Text | ohne `url` ja | Titel, höchstens 200 Zeichen. Mit `url` ersetzt er den Titel der Seite |
| `filament` | Text | ja, sobald Filamente angelegt sind | Name der Sorte, z. B. `PLA` |
| `color` | Text | nein | Farbname. Ohne Farbe (oder `Random`) wählt die Werkstatt |
| `qty` | Zahl | nein | Stückzahl, 1 bis 50, Standard 1 |
| `requestor_note` | Text | nein | Hinweis für die Werkstatt, höchstens 2000 Zeichen |
| `user` | Text | nein | Benutzername des Freundes. Ohne `user` gehört der Auftrag der Werkstatt |

Ohne `url` entsteht ein **Platzhalter**: ein Auftrag ohne Link und ohne Datei. Die Werkstatt hängt die Datei später selbst an.

```bash
curl -X POST https://druck.example.de/api/v1/orders \
  -H "Authorization: Bearer $PPP_TOKEN" -H "Content-Type: application/json" \
  -d '{"url": "https://www.printables.com/model/123", "filament": "PLA", "color": "Rot", "qty": 2, "user": "ben"}'
```

Antwort `201`: der [Auftrag](#der-auftrag). Ein gesperrter oder unbekannter Freund ergibt `404`, ein volles Kontingent `409`. Es gibt keinen Schutz gegen doppelte Aufträge: Schickt ein Bot dieselbe Anfrage zweimal, entstehen zwei Aufträge.

## Webhooks

Die App kann sich auch von selbst melden. Die Werkstatt trägt unter **Einstellungen → Vorschau & Slicer → Webhook** eine Adresse ein (z. B. den Webhook von Home Assistant oder n8n) und hakt die Ereignisse an. Dabei wird einmalig ein **Geheimnis** angezeigt, mit dem du die Echtheit der Meldungen prüfst. Adressen im Heimnetz sind erlaubt, Weiterleitungen werden nicht verfolgt.

| Ereignis | Wann |
|---|---|
| `order.created` | Ein neuer Auftrag ist da (Formular oder API) |
| `order.status` | Der Status hat sich geändert (per Weboberfläche oder API) |
| `order.print_state` | Die API hat `druckt` oder `fehlgeschlagen` gemeldet |
| `order.comment` | Jemand hat eine Rückfrage oder Antwort geschrieben |

Die Meldung ist ein `POST` mit JSON:

```json
{"event": "order.status", "at": "2026-12-23T14:30", "order": { … der Auftrag … }}
```

Bei `order.comment` kommt `"comment": {"by": "ben", "text": "…"}` dazu (`by` ist `null`, wenn die Werkstatt schrieb). Der Knopf **Testnachricht senden** schickt ein `ping`: `{"event": "ping", "at": "…"}`.

Kopfzeilen:

| Kopfzeile | Inhalt |
|---|---|
| `X-PPP-Event` | Name des Ereignisses |
| `X-PPP-Delivery` | Nummer der Meldung |
| `X-PPP-Timestamp` | Sekunden seit 1970 beim Senden |
| `X-PPP-Signature` | `sha256=` und der Hex-Wert von HMAC-SHA256 über `<Timestamp>.<Inhalt>` mit dem Geheimnis als Schlüssel |

Prüfen (Python):

```python
import hashlib, hmac

def echt(secret: str, headers, body: bytes) -> bool:
    mac = hmac.new(secret.encode(), headers["X-PPP-Timestamp"].encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest("sha256=" + mac, headers["X-PPP-Signature"])
```

Prüfe außerdem, dass der Zeitstempel nicht zu alt ist (z. B. höchstens ein Tag, wegen der Wiederholungen), wenn du dich gegen erneutes Abspielen schützen willst.

Zustellung: Jede Antwort mit einem `2xx`-Code gilt als angekommen. Sonst versucht PleasePrintit es nach 30 Sekunden, 5 Minuten, 30 Minuten, 2, 6 und 12 Stunden noch einmal (zusammen etwa 22 Stunden), auch nach einem Neustart. Danach gilt die Meldung als verloren. Die Einstellungen zeigen die letzten Zustellungen. Die **Reihenfolge ist bei Wiederholungen nicht garantiert**, nimm dafür `at`. Antworte schnell (innerhalb von 10 Sekunden) und arbeite danach.

## Fehler

Fehler kommen als JSON: `{"error": "Text"}`. Der Text ist englisch und fürs Log gedacht, nicht für Endnutzer.

| Code | Bedeutung |
|---|---|
| `400` | Body ist kein JSON-Objekt, ein Feld fehlt oder ist ungültig (Status, `used`, Filament, Stückzahl, Adresse …), oder weder `{id}` noch `file` wurde angegeben |
| `401` | Kein Token, ein falscher oder ein widerrufener |
| `403` | Dem Token fehlt die Berechtigung, oder der Demo-Modus ist an |
| `404` | Kein solcher Auftrag oder Freund, oder kein geplanter Auftrag mit diesem `file` |
| `405` | Falsche HTTP-Methode für diese Adresse |
| `409` | Mehrere geplante Aufträge haben dasselbe `file` (dann die ID nehmen), der Auftrag ist schon abgelehnt, in der Abholung, abgeholt, verschickt oder zugestellt, die Preis- und Zahlungsregeln verbieten die Änderung oder das Kontingent des Freundes ist voll |

## Hinweise für Entwickler

- Nimm die ID, wenn du sie hast. `file` ist eine Erleichterung für Programme, die nur den G-code-Namen kennen, und findet nur Aufträge im Status `geplant`. Setze den Auftrag in PleasePrintit also auf „Geplant“, bevor der Druck startet.
- Schreibende Anfragen werden nacheinander abgearbeitet. Halte die Wartezeit kurz und wiederhole nicht endlos: Ein `409` löst sich nicht von selbst.
- Zum Abfragen reicht `GET /orders?status=geplant`. Frage nicht öfter als nötig ab, eine Minute Abstand genügt für fast alles. Für schnelle Reaktionen sind Webhooks da.
- Die API braucht nicht den CSRF-Token der Formulare.
- Änderungen an dieser Seite und an der API stehen im [Änderungsprotokoll](../CHANGELOG.md).
