# PleasePrintit – Handbuch

**Deutsch** · [English](MANUAL.md)

Für alle, die PleasePrintit selbst betreiben: installieren, Freunde einladen, Wünsche abarbeiten, und was tun, wenn etwas klemmt.
Kurzfassung und Funktionsüberblick stehen in der [README](../README.md).

**Inhalt:** [1. Installation](#1-installation) · [2. Erste Schritte](#2-erste-schritte-als-admin) · [3. Freunde einladen](#3-freunde-einladen) · [4. Der Alltag](#4-der-alltag-in-der-werkstatt) · [5. FAQ](#5-faq) · [6. Troubleshooting](#6-troubleshooting)

---

## 1. Installation

Du brauchst **Docker mit Compose** auf einem Rechner, der läuft, wenn deine Freunde etwas einreichen sollen (PC, NAS, Raspberry Pi 4/5 mit 64-Bit-System). Das fertige Image gibt es für x86 und ARM64.

```sh
mkdir pleaseprintit && cd pleaseprintit
curl -fsSLO https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/compose.yaml
curl -fsSL -o .env https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/.env.example
nano .env                           # ADMIN_PASSWORD und SECRET_KEY ändern
mkdir -p data backups
sudo chown 1000:1000 data backups   # nur Linux: die App läuft im Container als Benutzer 1000
docker compose up -d
```

Danach läuft die App unter `http://<dein-rechner>:8080`. Melde dich mit dem Namen **admin** und deinem `ADMIN_PASSWORD` an.

| Einstellung in der `.env` | Pflicht | Bedeutung |
|---|---|---|
| `ADMIN_PASSWORD` | ja | Passwort des Kontos `admin` |
| `SECRET_KEY` | ja | lange Zufallszeichenkette; schützt Sitzungen und gespeicherte Zugänge. Später **nicht mehr ändern** |
| `PORT` | nein | Standard `8080` |
| `PUBLIC_URL` | nein | nur hinter HTTPS-Proxy, z. B. `https://druck.example.de`. Wird für Einladungslinks verwendet |
| `SMTP_…` | nein | für Status-Mails (siehe [6.6](#66-es-kommen-keine-mails-an)) |

**Schnelle Zufallszeichenkette:** `openssl rand -base64 36`

**Mit Git statt fertigem Image, oder mit Dockhand:** siehe [README → Starten](../README.md#starten) und [Alternative: mit Dockhand](../README.md#alternative-mit-dockhand).

**Von außen erreichbar machen:** Stell die App hinter einen Reverse Proxy mit HTTPS (Nginx Proxy Manager, Caddy, Traefik) und trag die Adresse als `PUBLIC_URL` ein. Der Proxy muss Uploads bis 100 MB durchlassen (Nginx: `client_max_body_size 110m;`).

**Update:** `docker compose pull && docker compose up -d`. Die Daten in `./data` bleiben erhalten.

## 2. Erste Schritte als Admin

1. **Einstellungen → Werkstatt:** Name deiner Werkstatt, Design, Währung und die Hausregeln (Deutsch, Englisch, Französisch). **Einstellungen → Drucker:** dein Druckbett (für die Prüfung, ob ein Modell passt).
2. **Filamente eintragen:** Was du da hast, mit Farbe und Preis pro kg. Freunde wählen daraus; ohne Preis gibt es keine Kostenschätzung.
3. **Impressum eintragen**, wenn die App im Internet erreichbar ist.
4. Optional: Status-Mails und Push-Nachrichten einrichten (**Einstellungen → Benachrichtigungen**), Vorschau für Thingiverse und Cults3D (**Vorschau & Slicer**), Slicer-Knöpfe.

<p align="center"><img src="einstellungen-filamente.png" alt="Einstellungen, Reiter Filamente: PETG, PLA und TPU mit Preis pro kg, Dichte und Farben" width="80%"></p>

*Einstellungen → Filamente: Preis pro kg, Dichte und die Farben, aus denen deine Freunde wählen.*

<p align="center"><img src="einstellungen-werkstatt.png" alt="Einstellungen, Reiter Werkstatt: Archiv, Aussehen mit Werkstattname und neun Designs, Währung, Limit offener Aufträge, Vorab zahlen, Trinkgeld" width="80%"></p>

*Einstellungen → Werkstatt: Archiv-Frist, Name und Design deiner Werkstatt, Währung, Limit offener Aufträge, Vorab zahlen und Trinkgeld.*

## 3. Freunde einladen

1. Unter **Freunde** auf **Einladungslink erzeugen** klicken und den Link per Chat verschicken.
<p align="center"><img src="freunde.png" alt="Seite Freunde mit einer offenen Einladung und drei Freunden" width="80%"></p>

2. Der Link gilt **7 Tage und nur einmal**. Dein Freund liest die Hausregeln, hakt sie an und wählt Namen (3–30 Zeichen) und Passwort (mind. 8 Zeichen).

<p align="center"><img src="einladung.png" alt="Willkommensseite für Freunde mit Feldern für Name und Passwort" width="80%"></p>

3. Als Vorlage für die Nachricht an deine Freunde:

> Hi! Ich habe eine kleine Druck-Werkstatt. Öffne diesen Link, such dir Namen und Passwort aus und reich deine Wünsche dort ein: `<Link>`. Tipp auf *Neuer Auftrag*, füg den Link zum Modell ein (oder lad eine STL-/3MF-/STEP-Datei hoch), wähl Filament und Stückzahl. Den Stand siehst du in der App. Unter *Profil* kannst du eine E-Mail eintragen, dann bekommst du Bescheid, wenn sich etwas ändert.

**Gruppe schrittweise vergrößern:** Es gibt keine feste Obergrenze für Freunde. Lade zuerst drei bis fünf ein, sammle eine Woche lang Rückmeldungen, und lade dann in Schüben nach. Pro Freund sind standardmäßig **50 offene Aufträge** und **500 MB** an 3D-Dateien erlaubt (die Zahl der offenen Aufträge ist in den Einstellungen änderbar). Unter **Freunde** kannst du jemanden jederzeit sperren.

**Als App auf den Startbildschirm.** Auf Handy und Tablet erscheint nach der Anmeldung ein Hinweis, wie das geht, je nach Browser mit dem Knopf **App installieren** (nur über HTTPS). Bietet der Browser keinen Knopf: **Teilen** → **Zum Home-Bildschirm**, in der App dort einmal neu anmelden. **Nicht mehr anzeigen** blendet den Hinweis auf diesem Gerät aus.

## 4. Der Alltag in der Werkstatt

**So reicht ein Freund einen Wunsch ein.** Über **Neuer Auftrag** fügt er einen Link ein oder zieht eine oder mehrere STL-, 3MF- oder STEP-Dateien in das Feld, wählt Filament und Farbe („Random“ heißt: du suchst aus) und die Stückzahl. Jede Datei wird einzeln gemessen; passt eine nicht aufs Druckbett, sagt die App das sofort.

<p align="center"><img src="neuer-auftrag.png" alt="Formular Neuer Auftrag: Link oder Datei, Filament und Farbe, Stückzahl und Titel" width="60%"></p>

Danach sieht der Freund seine Aufträge mit Status und, wenn du Preise eingetragen hast, den Preis.

<p align="center"><img src="meine-auftraege.png" alt="Liste Meine Aufträge aus Sicht eines Freundes, ein Auftrag Geplant, einer Gedruckt" width="80%"></p>

**Die Warteschlange.** Alle offenen Wünsche mit Vorschaubild, Filament, Gewicht und Materialkosten. Filtern und Suchen geht oben.

<p align="center"><img src="auftraege.png" alt="Auftragsliste der Werkstatt mit Status, Filament, Gewicht und Materialkosten" width="80%"></p>

**Ein Auftrag.** Drehbare 3D-Vorschau, Maße und die Prüfung, ob das Modell aufs Druckbett passt. Der Status läuft **Eingereicht → Geplant → Gedruckt** (danach entweder *Abholung* → *Abgeholt* mit vorgeschlagenen Zeiten, oder bei Versand *Unterwegs* → *Zugestellt* mit Sendungsnummer) oder **Abgelehnt** mit Grund. Mit einem Klick öffnest du die Datei im Slicer.

**Mehrere Dateien in einem Auftrag** (bis 20, je Upload zusammen bis 100 MB), etwa für mehrteilige Modelle:

- Ein Klick auf den Dateinamen zeigt dieses Teil in der 3D-Vorschau.
- Mit den Häkchen wählst du, welche Dateien in den Preis zählen, dann **Auswahl speichern**. Ein Stück ist ein Satz aller angehakten Dateien. Schon abgebuchte oder festgehaltene Preise ändern sich dadurch nicht.
- Die Slicer-Knöpfe fragen, welche Datei geöffnet werden soll. Jede Datei lässt sich einzeln herunterladen oder löschen.
- Unter **Weitere 3D-Dateien hinzufügen** legst du Dateien nach, auch zu einem Link. Zum Ersetzen die alte Datei löschen. Bei zu großen Teilen bekommst du als Werkstatt nur einen Hinweis.

<p align="center"><img src="auftrag-3d.png" alt="Auftrag mit drehbarer 3D-Vorschau, Fortschritt und Kostenschätzung im dunklen Design" width="80%"></p>

**Rückfragen.** Du und dein Freund schreibt euch direkt am Auftrag, die andere Seite bekommt eine Mail. Dazu gibt es eine **interne Notiz**, die nur du siehst. So ist alles am Auftrag nachlesbar und nicht im Chat verstreut.

<p align="center"><img src="rueckfragen.png" alt="Auftrag aus Sicht eines Freundes mit Platz in der Warteschlange und Rückfragen an die Werkstatt" width="80%"></p>

**Foto und „Nochmal drucken“.** Nach dem Druck kannst du ein Foto hochladen. Es geht mit der Mail „Gedruckt“ raus. Dein Freund kann mit einem Klick dasselbe nochmal bestellen.

<p align="center"><img src="foto-nochmal.png" alt="Gedruckter Auftrag mit Foto vom fertigen Druck und Knopf „Nochmal drucken“ im dunklen Design" width="80%"></p>

**Archiv und Statistik.** Fertige Aufträge wandern nach einer einstellbaren Frist ins Archiv (durchsuchbar). Die Statistik zeigt Aufträge, Gramm und Kosten pro Monat.

**Sicherung.** Täglich entsteht eine Sicherung in `./backups`, die letzten 14 bleiben.
- Jetzt sichern: `docker compose run --rm backup python backup.py --once`
- Prüfen: `docker compose run --rm backup python backup.py --check /backups/<datei>.tar.gz`
- Wiederherstellen: `docker compose stop app`, Archiv nach `./data` auspacken, `docker compose start app`.
- **In der Oberfläche** (Einstellungen → Werkstatt → Sicherung des Systems): Datenbank und Bilder herunterladen oder hochladen, bis 100 MB, ohne 3D-Dateien. Nach einer Neuinstallation mit dem Admin-Passwort anmelden und die Datei hochladen. Freunde müssen sich danach neu anmelden. Mit neuem `SECRET_KEY` gespeicherte API-Schlüssel neu eingeben.
- **3D-Dateien auf eigenem Laufwerk:** App stoppen, `data/models` in den neuen Ordner verschieben, `sudo chown -R 1000:1000 <ordner>`, in `.env` `MODELS_PATH=<ordner>` und `COMPOSE_FILE=compose.yaml:compose.models.yaml` eintragen, `docker compose up -d`.

**Spoolman.** Adresse unter Einstellungen → Verbindungen eintragen, dann unter Filamente „Aus Spoolman übernehmen“. Die App muss Spoolman im Netz erreichen; eine Anmeldung vor Spoolman wird nicht unterstützt. Der Bestand ändert sich nur beim Klick.

## 5. FAQ

**Müssen meine Freunde ein Konto anlegen?**
Ja, aber nur einmal und nur per Einladungslink. Ohne Einladung kommt niemand rein.

**Was kostet das?**
Die App ist kostenlos (MIT-Lizenz). Sie verarbeitet kein Geld. Vorab-Zahlung, Guthaben und Preis-Aushandeln rechnen nur mit; bezahlt wird außerhalb der App (bar, PayPal).

**Welche Dateien und Links gehen?**
Dateien: STL, 3MF, STEP, auch mehrere pro Auftrag (bis 20, je Upload zusammen bis 100 MB). Links: jeder Link. Titel und Bild holt die App automatisch von Printables; bei Thingiverse und Cults3D mit einem eigenen, kostenlosen Zugang; bei MakerWorld gibt der Freund Titel und Bild selbst an (die Seite sperrt den Abruf).

**Brauche ich eine Domain und HTTPS?**
Nur, wenn deine Freunde von außerhalb deines Heimnetzes zugreifen sollen. Im eigenen WLAN genügt `http://<rechner>:8080`.

**Läuft das auf einem Raspberry Pi?**
Ja, auf Pi 4 und 5 mit **64-Bit**-System. Ein 32-Bit-System wird nicht unterstützt.

**Wo liegen meine Daten?**
Alles in `./data` (Datenbank, Vorschaubilder, 3D-Dateien), Sicherungen in `./backups`. Es geht nichts an Dritte, außer dem Abruf von Link-Vorschauen bei den jeweiligen Modellseiten.

**Wie ändere ich mein Admin-Passwort?**
`ADMIN_PASSWORD` in der `.env` ändern und `docker compose up -d` ausführen.

**Wie sperre ich einen Freund oder setze ein Passwort zurück?**
Unter **Freunde**. Freunde können sich auch selbst über „Passwort vergessen“ eine Mail schicken lassen, sofern sie eine E-Mail im Profil haben und du Mails eingerichtet hast.

**In welchen Sprachen gibt es die App?**
Deutsch, Englisch und Französisch. Jeder wählt seine Sprache unten auf der Seite oder im Profil; Status-Mails gehen in der Sprache des Empfängers raus.

**Geht es auch ohne Mail, ntfy oder Apprise, direkt mit Push in der App?**
Ja, wenn PleasePrintit unter HTTPS läuft (`PUBLIC_URL` beginnt mit `https://`). Dann steht im **Profil** jedes Freundes „Push-Nachrichten auf diesem Gerät“. Ein Klick auf **Push einschalten** und das Erlauben im Browser genügen, danach kommen Statusänderungen und Nachrichten als Benachrichtigung, auch wenn die App geschlossen ist. Es gelten dieselbe Stufe und dasselbe „pausieren“ wie für die anderen Wege. Du selbst schaltest Push unter **Einstellungen → Benachrichtigungen** ein und bekommst neue Aufträge und Kommentare. Jedes Gerät wird einzeln eingeschaltet, höchstens 10 je Konto. Mit **Testnachricht schicken** prüfst du es sofort. Einrichten musst du dafür nichts: Den nötigen Schlüssel erzeugt die App selbst und legt ihn verschlüsselt in der Datenbank ab.

## 6. Troubleshooting

Zuerst immer ins Protokoll schauen: `docker compose logs --tail 100 app`. Den Zustand siehst du mit `docker compose ps` (die App sollte `healthy` sein).

### 6.1 Der Container startet immer wieder neu, im Log steht `KeyError: 'SECRET_KEY'` oder `'ADMIN_PASSWORD'`
Die `.env` fehlt, liegt am falschen Ort oder die beiden Zeilen sind leer. Sie muss **neben der `compose.yaml`** liegen und beide Werte enthalten. Danach `docker compose up -d`.

### 6.2 `unable to open database file` oder `Permission denied`
Unter Linux gehört `./data` dem falschen Benutzer. Die App läuft als Benutzer 1000:
```sh
sudo chown 1000:1000 data backups
docker compose up -d
```

### 6.3 `port is already allocated` / `address already in use`
Port 8080 ist schon belegt. In der `.env` einen anderen Port setzen, z. B. `PORT=8090`, dann `docker compose up -d`.

### 6.4 Fehler `compose.server.yaml: no such file` oder die Einladungslinks zeigen eine fremde Adresse
Deine `.env` stammt aus einer älteren `.env.example`, in der zwei Zeilen für einen anderen Server standen. Lösche oder kommentiere diese Zeilen in der `.env` aus:
```
PUBLIC_URL=https://…
COMPOSE_FILE=compose.yaml:compose.server.yaml
```
`PUBLIC_URL` brauchst du nur hinter einem HTTPS-Proxy, und dann mit **deiner** Adresse.

### 6.5 Anmelden klappt nicht (Seite lädt neu, man ist nicht eingeloggt)
- Ist `PUBLIC_URL` mit `https://` gesetzt, funktionieren Anmeldungen nur über **HTTPS**. Über `http://<ip>:8080` setzt der Browser das sichere Cookie nicht. Entweder über die HTTPS-Adresse öffnen oder `PUBLIC_URL` entfernen.
- **„Zu viele Fehlversuche. Bitte 15 Minuten warten.“** Nach mehreren falschen Anmeldungen wird die IP 15 Minuten gesperrt. `docker compose restart app` hebt die Sperre sofort auf.
- Admin-Passwort vergessen: `ADMIN_PASSWORD` in der `.env` ändern, `docker compose up -d`.

### 6.6 Es kommen keine Mails an
1. Sind die `SMTP_…`-Zeilen in der `.env` gesetzt? Unter **Freunde** steht unten „Status-Mails: eingerichtet“, sonst nicht.
2. Nimm bei Gmail, GMX, web.de und anderen ein **App-Passwort**, nicht dein normales Passwort.
3. `SMTP_SECURITY` muss zum Port passen: `starttls` mit Port 587, `ssl` mit Port 465.
4. Unter **Profil** gibt es eine **Testmail**. Schlägt der Versand fehl, steht der Grund im Log (`docker compose logs --tail 50 app`).
5. Auch der Empfänger muss im Profil eine E-Mail eingetragen haben und Mails nicht pausiert haben. Schau auch im Spam-Ordner nach.

Alternativ geht eine Push-Nachricht an dich über ntfy (**Einstellungen → Benachrichtigungen**).

### 6.7 „Diese Einladung ist ungültig oder abgelaufen“
Ein Einladungslink gilt **7 Tage** und kann **nur einmal** benutzt werden. Erzeuge unter **Freunde** einen neuen. Auch der Kurzcode wird nur einmal akzeptiert.

### 6.8 „Die Datei ist zu groß (max. 100 MB)“ oder ein Upload bricht mit Fehler 413 ab
Die App erlaubt bis zu 100 MB. Steht ein Reverse Proxy davor, muss der ebenfalls so große Uploads zulassen. Bei Nginx und Nginx Proxy Manager: `client_max_body_size 110m;`.

### 6.9 Es erscheint kein Titel oder Vorschaubild für einen Link
- **MakerWorld** sperrt den Abruf. Der Freund trägt Titel und Bild selbst ein (aufklappbar im Formular).
- **Thingiverse und Cults3D** brauchen einen eigenen, kostenlosen Zugang: **Einstellungen → Vorschau & Slicer → Link-Vorschau**, Anleitung in der [README](../README.md#optional-vorschau-für-thingiverse-und-cults3d).
- Hast du nach dem Eintragen den `SECRET_KEY` geändert, sind die gespeicherten Zugänge nicht mehr lesbar. Dann gib sie einfach neu ein.

### 6.10 Auf dem Raspberry Pi: `exec format error` oder das Image lässt sich nicht laden
Das Image gibt es für x86-64 und ARM64. Auf einem 32-Bit-Raspberry-Pi-System geht es nicht. Installiere ein 64-Bit-System (Raspberry Pi OS 64-Bit).

### 6.11 Nach einem Update ist alles anders oder kaputt
Daten bleiben in `./data`. Wenn etwas hakt: `docker compose logs --tail 100 app`, dann notfalls aus der letzten Sicherung wiederherstellen (siehe [Sicherung](#4-der-alltag-in-der-werkstatt)). Willst du nicht automatisch auf `latest` springen, nimm in der `compose.yaml` einen festen Tag, z. B. `:1.8`.

### 6.12 Push-Nachrichten: Der Bereich fehlt, oder es kommt nichts an
1. **Bereich fehlt:** Push gibt es nur unter HTTPS. Prüfe in der `.env`, dass `PUBLIC_URL` mit `https://` beginnt, und starte den Container neu.
2. **iPhone/iPad:** Push geht erst ab iOS 16.4 und nur in der installierten App. In Safari **Teilen → Zum Home-Bildschirm**, die App von dort öffnen und Push dort einschalten.
3. **„Benachrichtigungen sind blockiert“:** Im Browser (Schloss neben der Adresse) bzw. in den System-Einstellungen des Handys Benachrichtigungen für die Seite erlauben und neu laden.
4. **Testnachricht kommt nicht an:** Energiesparmodus oder „Nicht stören“ am Handy prüfen. Der Server muss die Push-Dienste von Google, Mozilla, Apple und Microsoft über HTTPS erreichen können.
5. **Nach Änderung von `SECRET_KEY`:** Der Push-Schlüssel ist dann nicht mehr lesbar, die App erzeugt einen neuen und verwirft die alten Geräte. Push auf jedem Gerät einmal neu einschalten.

### Hilft nichts davon?
Öffne ein [Issue](https://github.com/neodk2004/pleaseprintit/issues) und beschreibe, was du gemacht hast und was passiert ist. Häng den relevanten Teil des Logs an, aber **ohne Passwörter und ohne den Inhalt deiner `.env`**.
