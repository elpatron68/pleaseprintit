# Zeitraffer am Auftrag

Stand 2026-12-07. Nach einem von der App gestarteten Druck legt die Creality K2 eine MP4 ab. Die Liste kommt über den vorhandenen WebSocket auf Port 9999 (`reqElapseVideoList`). Der Download ist `http://<Drucker-Host>/downloads/video/<id>.mp4` auf Port 80, ohne API-Schlüssel. Ein Eintrag nennt `gcodename`, `videoname` (nur Ziffern und `.mp4`), `starttime` und `size`.

## Ziel

- Sobald der Drucker den gesendeten G-code als fertig meldet, speichert die App das passende Zeitraffervideo am Auftrag. Der Status bleibt `geplant`.
- Werkstatt und Auftraggeber sehen es auf der Auftragsseite und können es abspielen. Andere Personen bekommen es nicht.
- Die Mail „Gedruckt“ bleibt unverändert und hängt nur das Standbild an.
- Das Standbild aus der Kamera-Spezifikation bleibt ein eigener Schritt. Eine fehlende Kamera-Adresse oder ein fehlgeschlagenes Foto verhindert das Video nicht.

## Datei am Auftrag

`links` bekommt die Spalte `video` (`TEXT`), nur per `ALTER TABLE` in `db()`, nichts wird gelöscht oder umbenannt. Leer heißt: noch kein Video.

Die Datei liegt in `IMAGES`, Name `{id}-zeitraffer-{token}.mp4`. Der Token ist `secrets.token_hex(4)`. Der Ordner wird schon vollständig gesichert. `backup.check` verlangt zusätzlich, dass eine gesetzte `links.video` im Archiv liegt.

Beim Löschen eines Auftrags wird die Datei wie das Foto entfernt.

## Wann gespeichert wird

`run_camera` bleibt der eine Hintergrundfaden und ruft weiterhin alle 15 Sekunden `capture_due` auf. `capture_due` liest den Druckerstatus einmal. Nur `state == "complete"` und ein Dateiname lösen etwas aus. `cancelled` und `error` speichern nichts.

Danach laufen zwei Schritte. Jeder fängt seine eigenen Fehler, schreibt sie ins Log und lässt den anderen Schritt in derselben Runde weiterlaufen.

1. **Standbild**, nur wenn `camera_url` gesetzt ist. Verhalten wie bisher: passendes `print_file`, leeres `photo`, ein JPEG von go2rtc. Ein vorhandenes Foto wird nicht ersetzt.
2. **Video**, sobald `printer_url` gesetzt ist. Es braucht keine Kamera-Adresse. Gesucht wird die Zeile mit diesem `print_file` und leerem `video`. Gibt es mehrere, gilt die kleinste `id`. Ist `video` schon gesetzt, bleibt es liegen.

`host` ist der Hostname aus `printer_url`. Fehlt er, endet der Video-Schritt. `creality.videos(host)` liefert die Liste. `creality.pick_video(entries, print_file)` wählt den Eintrag: `gcodename` muss genau `print_file` sein, fehlt `gcodename`, gilt das letzte Pfadstück von `name`. Bei mehreren Treffern gilt das größte `starttime`. `videoname` muss `^[0-9]+\.mp4$` sein. `size` fehlt, ist keine Zahl, ist 0 oder liegt über 100 MB: der Eintrag fällt weg. Kein Treffer lässt `video` leer.

`creality.fetch_video(host, videoname)` holt genau `http://{host}/downloads/video/{videoname}`, Port 80, Schema `http`, auch wenn Moonraker über `https` eingetragen ist. Keine Weiterleitung, keine andere Adresse, Abbruch nach 30 Sekunden, höchstens 100 MB plus ein Byte. Die ersten 32 Bytes müssen `ftyp` enthalten. Sonst bleibt `video` leer. Solange der Drucker denselben abgeschlossenen Job meldet, versucht die nächste Runde es erneut. Startet vorher ein anderer Druck, ist das Fenster zu.

Schreiben wie beim Foto: unter `WRITE`, Datei zuerst, dann `UPDATE … WHERE video IS NULL OR video = ''`. Trifft das Update nicht genau eine Zeile, wird die Datei gelöscht.

## Anzeige

`GET /video/<name>` sucht `links.video`. Fremde und nicht angemeldete Personen laufen über `get_entry` und bekommen 404. Die Antwort kommt von `send_from_directory`, damit der Browser Ausschnitte anfordern und spulen kann. Der Dateiname enthält einen Token und ändert sich nicht, deshalb kein `no-store`.

Auf der Auftragsseite steht das Video neben dem Foto, sobald `video` gesetzt ist. Ein `<video controls>` ohne Autoplay, Quelle nur diese Route. Beschriftung `Zeitraffer`, Englisch „Timelapse“, Französisch „Accéléré“. Kein `|safe` auf Nutzerdaten.

## Bausteine

| Teil | Aufgabe |
|---|---|
| `creality.py` | Liste lesen, `pick_video`, die MP4 holen und prüfen |
| `app.py` | Spalte, `capture_due` in zwei Schritte, Route, Löschen der Datei |
| `templates/detail.html` | Spieler |
| `i18n.py` | Die Beschriftung auf Deutsch, Englisch, Französisch |
| `backup.py` | `links.video` im Prüflauf |
| `CHANGELOG.md`, `CHANGELOG.en.md` | Eintrag unter `## [Unreleased]` |

Keine neue Abhängigkeit. Der Drucker muss Zeitraffer selbst eingeschaltet haben. Die App schaltet ihn nicht ein und löscht nichts auf dem Drucker.

## Tests

- Parser: ein Eintrag mit passendem `gcodename`, einer ohne, einer mit fremdem Namen. Es gewinnt der neueste passende. Ein `videoname` mit Pfad oder Buchstaben fällt weg. `size` über 100 MB fällt weg.
- `complete` und passender Name bei leerem `video` speichert die MP4, der Status bleibt `geplant`.
- Dieselbe Runde speichert das Foto weiter, auch wenn die Videoliste leer ist. Ohne `camera_url` wird das Video trotzdem gespeichert.
- `cancelled` speichert kein Video.
- Ein vorhandenes Video wird nicht ersetzt.
- Zu großer oder kein MP4-Inhalt wird verworfen, die Datei liegt danach nicht herum.
- Auftraggeber und Werkstatt bekommen die Datei. Ein anderer Freund bekommt 404.
- Die Mail „Gedruckt“ enthält das Video nicht.
- `backup.check` meldet ein gesetztes `video`, dessen Datei im Archiv fehlt.

## Grenzen

Die App speichert ein Video pro Auftrag. Ein späterer Lauf derselben Datei ersetzt es nicht. Erscheint die MP4 erst, nachdem schon der nächste Druck läuft, bleibt der Auftrag ohne Video. Deckbild und Dauer aus der Liste werden nicht übernommen.
