# Kamera am Auftrag

Stand 2026-12-06. Die Creality-K2-Kamera spricht nur WebRTC auf Port 8000 (`/call/webrtc_local`). Die App holt kein WebRTC. Auf dem Unraid läuft go2rtc und liefert ein JPEG. Die App lädt dieses JPEG serverseitig, so wie sie den Druckerstatus abfragt.

## Ziel

- Sobald der Drucker einen von der App gestarteten Job als fertig meldet, liegt ein Standbild am Auftrag. Der Status bleibt `geplant`.
- Dieses Bild ist das vorhandene Foto vom fertigen Druck. Der Freund sieht es im Auftrag. Die Mail „Gedruckt“ hängt es an, wenn der Status später auf `gedruckt` gesetzt wird.
- Solange der Drucker genau diese Datei druckt oder pausiert, sehen die Werkstatt und der Auftraggeber ein Livebild auf der Auftragsseite. Andere Personen bekommen es nicht.

## Einstellung

Unter Einstellungen → Drucker gibt es ein Feld `camera_url` (Setting, kein Geheimnis). Leer heißt: keine Kamera, kein Poll, kein Livebild.

Die Adresse muss aus dem Container erreichbar sein, also der Unraid-Host im LAN, nicht `localhost` im Container. Beispiel: `http://192.168.177.5:1984/api/frame.jpeg?src=k2`.

Erlaubt sind nur `http` und `https`, ohne Benutzer, Passwort, Weiterleitung oder Fragment. Die Werkstatt setzt die Adresse, deshalb gilt die SSRF-Sperre aus `preview.py` hier nicht, analog zu `ntfy.py`. Ein Abruf bricht nach 5 Sekunden ab und nimmt höchstens `MAX_IMAGE` Bytes. Der Inhalt muss ein JPEG, PNG, GIF oder WebP sein (`image_ext`). Sonst wird er verworfen.

## Dateiname am Auftrag

`links` bekommt die Spalte `print_file` (`TEXT`), nur per `ALTER TABLE` in `db()`, nichts wird gelöscht oder umbenannt.

`start_print` schreibt den Namen aus `moonraker.gcode_name` nach erfolgreichem `creality.begin`. Ein erneutes Senden überschreibt den Namen. Der Vergleich mit Moonraker nutzt das letzte Pfadstück von `print_stats.filename`.

## Standbild

Ein Hintergrundfaden im einen Gunicorn-Prozess (`--threads`, nie mehrere Worker) ruft alle 15 Sekunden `capture_due` auf, sobald `camera_url` gesetzt ist. Ohne Adresse tut der Faden nichts. Er startet nur im laufenden Server, nicht beim Import durch die Tests. Tests rufen `capture_due` direkt auf.

`capture_due` liest den Druckerstatus. Nur `state == "complete"` und ein passender `print_file` lösen ein Bild aus. `cancelled` und `error` speichern nichts. Gibt es schon ein `photo`, bleibt es liegen, auch ein von Hand hochgeladenes. Ist die Kamera nicht erreichbar oder der Inhalt kein Bild, bleibt `photo` leer; der nächste Durchlauf versucht es erneut, solange der Drucker denselben abgeschlossenen Job meldet.

Das Bild wird wie in `save_photo` unter `IMAGES` gespeichert (`{id}-foto-{token}.{ext}`) und in `links.photo` eingetragen. Der Auftragsstatus ändert sich nicht. Es geht in diesem Moment keine Mail raus.

## Livebild

`GET /entry/<id>/camera` prüft den Auftrag über `get_entry` (fremde Aufträge sind 404). Die Antwort ist das aktuelle JPEG von `camera_url`, `Cache-Control: no-store`. Sie kommt nur, wenn `print_file` gesetzt ist und der Drucker diese Datei gerade `printing` oder `paused` hat. Sonst 404.

Auf der Auftragsseite binden Werkstatt und Auftraggeber das Bild ein, solange diese Bedingung gilt. `static/camera.js` setzt die Adresse alle 3 Sekunden neu. Andere sehen weder das Bild noch eine nutzbare Adresse. Die Druckerstatuszeile der Werkstatt bleibt unverändert und erscheint nicht für Freunde.

## Mail

`status_mail` hängt `links.photo` bereits an, wenn der Status `gedruckt` ist. Das Kamera-Standbild ist dieses Foto, deshalb geht es ohne zweiten Versandweg mit der Mail „Gedruckt“ an den Auftraggeber. Ohne SMTP, ohne Adresse oder bei `mute` bleibt das Bild im Auftrag sichtbar und die Mail fällt aus, wie bisher.

## Bausteine

| Teil | Aufgabe |
|---|---|
| `camera.py` | Adresse prüfen, ein Bild holen, kein Redirect, Größen- und Typgrenze |
| `app.py` | Spalte, Setting, `capture_due`, Route, Speichern des Dateinamens |
| `templates/settings.html` | Feld und Hinweis |
| `templates/detail.html`, `static/camera.js` | Livebild |
| `Dockerfile`-Kontext | `!camera.py` in `.dockerignore` und `COPY` im `Dockerfile` |
| `i18n.py` | Neue UI-Texte auf Deutsch, Englisch, Französisch; JS-Texte zusätzlich in `JS_KEYS` |
| `CHANGELOG.md`, `CHANGELOG.en.md` | Eintrag unter `## [Unreleased]` |

## Tests

- `complete` und passender Name bei leerem Foto speichert das Bild, der Status bleibt `geplant`.
- `cancelled` speichert nichts.
- Vorhandenes Foto wird nicht ersetzt.
- Ungültiger Kamera-Inhalt wird verworfen.
- Der Auftraggeber und die Werkstatt bekommen das Livebild, solange diese Datei druckt. Ein anderer Freund bekommt 404.
- Die Mail „Gedruckt“ enthält das gespeicherte Bild als Anhang.

## Grenzen

go2rtc richtet die Werkstatt selbst ein. Die App startet es nicht. Ein flüssiger WebRTC-Strom im Browser ist nicht Teil davon. Pro Auftrag wird ein Standbild gespeichert, solange noch kein Foto da ist. Ein späterer Lauf und ein von Hand gesetztes Foto ersetzen es nicht.
