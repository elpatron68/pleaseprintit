<p align="center">
  <img src="static/logo.svg" alt="PleasePrintit-Logo" width="112">
</p>

<h1 align="center">PleasePrintit – 3D-Druck-Aufträge verwalten, selbst gehostet</h1>

<p align="center"><b>Deutsch</b> · <a href="README.en.md">English</a></p>

<p align="center">
  <b>Die kleine Druck-Werkstatt für deinen 3D-Drucker.</b><br>
  Freunde reichen Druckwünsche ein, du arbeitest sie sortiert ab. Schluss mit Links im Chat-Verlauf.
</p>

<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/actions/workflows/ci.yml"><img src="https://github.com/neodk2004/pleaseprintit/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/Raspberry%20Pi-ARM64-C51A4A?logo=raspberrypi&logoColor=white" alt="Läuft auf Raspberry Pi (ARM64)">
  <a href="LICENSE"><img src="https://img.shields.io/badge/Lizenz-MIT-green" alt="Lizenz: MIT"></a>
</p>
<p align="center">
  <a href="https://ko-fi.com/E8R028M0YO"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Unterstütze mich auf Ko-fi"></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.png">
    <img src="docs/hero-light.png" alt="Warteschlange, Auftrag mit 3D-Vorschau und Handy-Ansicht von PleasePrintit" width="100%">
  </picture>
</p>

<p align="center">
  <a href="#live-demo">Live-Demo</a> ·
  <a href="#aktivität">Aktivität</a> ·
  <a href="#so-läufts-ab">So läuft's ab</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#funktionen">Funktionen</a> ·
  <a href="#welches-tool-passt-zu-dir">Vergleich</a>
</p>
<p align="center">
  <a href="docs/HANDBUCH.md">Handbuch</a> ·
  <a href="docs/API.md">API</a> ·
  <a href="#starten">Starten</a> ·
  <a href="#nur-mit-dem-fertigen-image-ohne-git">Fertiges Image</a> ·
  <a href="#alternative-mit-dockhand">Dockhand</a> ·
  <a href="#erste-schritte-als-admin">Erste Schritte</a> ·
  <a href="#update">Update</a> ·
  <a href="#daten-und-sicherung">Sicherung</a> ·
  <a href="#mitmachen">Mitmachen</a>
</p>

---

> [!TIP]
> **Mehr als ein Drucker?** Die Edition **[PleasePrintit Farm](https://github.com/neodk2004/pleaseprintit-farm)** ist als **Version 1.0** erschienen: mehrere Drucker mit eigener Warteschlange, Zuweisung per Drag-and-drop und Anmeldung per OpenID Connect (SSO). Rückmeldungen gern als [Issue im Farm-Repo](https://github.com/neodk2004/pleaseprintit-farm/issues).

Wer einen 3D-Drucker hat, kennt das: „Kannst du mir das mal drucken?“, dazu ein Link, irgendwo zwischen Urlaubsfotos und Sprachnachrichten. **PleasePrintit** sammelt diese Wünsche an einem Ort. Freunde melden sich über einen persönlichen Einladungslink an, reichen Modelle mit Filament, Farbe und Stückzahl ein und sehen jederzeit, wie weit ihr Auftrag ist. Du bekommst eine aufgeräumte Liste mit Vorschau und arbeitest sie in Ruhe ab.

Gedacht für den privaten Kreis von einer Handvoll bis etwa 50 Leuten, selbst gehostet mit Docker, ohne Cloud und ohne Tracking. Läuft auf dem NAS, einem kleinen Server oder einem **Raspberry Pi**: fertiges Image, ein Befehl, keine Datenbank einzurichten.

> **In English:** PleasePrintit is a self-hosted **3D print request queue** for people who own a 3D printer and keep getting “can you print this for me?” messages. Friends join via invite link and submit print requests from Printables, MakerWorld or Thingiverse links or their own STL/3MF files, pick filament and color, and track the status (submitted → planned → printed). You get a sorted queue with an in-browser 3D model viewer, build-plate fit check, filament weight and cost estimate, e-mail notifications and daily backups. Runs as a hardened Docker container (Flask, SQLite, three.js) with a prebuilt multi-arch image (amd64 and arm64, so a Raspberry Pi works too) and deploys with Docker Compose or Dockhand. The user interface is available in German, English and French. **→ [Full English guide](README.en.md)**

## Live-Demo

Zum Ausprobieren, ganz ohne Installation: **[demo.neodk.ipv64.de](https://demo.neodk.ipv64.de)**

| Anmelden als | Name | Passwort |
| --- | --- | --- |
| Werkstatt (Admin) | `admin` | `demo1234` |
| Freundin | `clara` | `demo1234` |

Die Demo enthält Beispieldaten und wird alle 3 Stunden zurückgesetzt. Mail, Links, Einstellungen und neue Konten sind gesperrt. Bitte trage nichts Echtes ein.

## Aktivität

<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/commits/main"><img src="https://img.shields.io/github/last-commit/neodk2004/pleaseprintit?label=letzter%20Commit&color=e8620f" alt="Letzter Commit"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/neodk2004/pleaseprintit?label=Commits%20pro%20Monat&color=e8620f" alt="Commits pro Monat"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/issues"><img src="https://img.shields.io/github/issues/neodk2004/pleaseprintit?label=offene%20Issues" alt="Offene Issues"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/pulls"><img src="https://img.shields.io/github/issues-pr/neodk2004/pleaseprintit?label=offene%20PRs" alt="Offene Pull Requests"></a>
  <img src="https://img.shields.io/github/repo-size/neodk2004/pleaseprintit?label=Gr%C3%B6%C3%9Fe" alt="Größe des Repos">
</p>
<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/stargazers"><img src="https://img.shields.io/github/stars/neodk2004/pleaseprintit?style=social" alt="GitHub-Sterne"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/watchers"><img src="https://img.shields.io/github/watchers/neodk2004/pleaseprintit?style=social" alt="Beobachter"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/forks"><img src="https://img.shields.io/github/forks/neodk2004/pleaseprintit?style=social" alt="Forks"></a>
</p>

<p align="center">
  <img src="https://repobeats.axiom.co/api/embed/9b0f452afa10ecb07d7a3c37da9e1453b1e60937.svg" alt="Aktivität des Repos (Repobeats)" width="100%">
</p>

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## So läuft's ab

```mermaid
flowchart LR
    A["✉️ Einladungslink<br>vom Admin"] --> B["📝 Freund reicht<br>Druckwunsch ein"]
    B --> C["📥 Eingereicht"]
    C --> D["🗓️ Geplant"]
    D --> E["✅ Gedruckt"]
    C -.-> F["❌ Abgelehnt<br>mit Grund"]
```

| | Für deine Freunde | Für dich |
|---|---|---|
| **1** | Einladungslink öffnen, Name und Passwort wählen | Unter **Freunde** einen Einladungslink erzeugen und verschicken |
| **2** | **Neuer Auftrag:** Link einfügen oder STL, 3MF oder STEP hochladen, Filament, Farbe und Stückzahl wählen | Die Warteschlange mit Vorschau, Gewicht und Kosten ansehen |
| **3** | Status verfolgen, auf Wunsch per E-Mail | Auftrag planen, drucken, abhaken |

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Screenshots

<p align="center">
  <img src="docs/auftraege.png" alt="Auftragsliste der Werkstatt mit Status, Filament, Gewicht und Materialkosten" width="49%">
  <img src="docs/auftrag-3d.png" alt="Auftrag mit drehbarer 3D-Vorschau, Fortschritt und Kostenschätzung im dunklen Design" width="49%">
</p>
<p align="center">
  <img src="docs/rueckfragen.png" alt="Auftrag aus Sicht eines Freundes mit Platz in der Warteschlange und Rückfragen an die Werkstatt" width="49%">
  <img src="docs/foto-nochmal.png" alt="Gedruckter Auftrag mit Foto vom fertigen Druck und Knopf „Nochmal drucken“ im dunklen Design" width="49%">
</p>
<p align="center"><sub>Oben links: die Warteschlange der Werkstatt. Oben rechts: ein Auftrag mit 3D-Vorschau. Unten links: Platz in der Warteschlange und Rückfragen. Unten rechts: Foto vom fertigen Druck und „Nochmal drucken“. Alle Namen, Modelle und Fotos sind Demodaten.</sub></p>

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Funktionen

**Auf einen Blick.** Darunter steht, wer was sieht, und zum Aufklappen jede Funktion im Detail.

<table>
<tr>
<td align="center" width="33%">🔗<br><b>Link oder Datei</b><br><sub>Jeder Link, STL, 3MF, STEP</sub></td>
<td align="center" width="33%">🧊<br><b>3D-Vorschau</b><br><sub>Drehen, Maße, passt aufs Bett?</sub></td>
<td align="center" width="33%">🖨️<br><b>In Slicer öffnen</b><br><sub>Orca, Bambu Studio, Creality</sub></td>
</tr>
<tr>
<td align="center" width="33%">📊<br><b>Klarer Status &amp; Versand</b><br><sub>Ablauf-Leiste, Sendungsnummer</sub></td>
<td align="center" width="33%">💬<br><b>Rückfragen</b><br><sub>Direkt am Auftrag, mit Mail</sub></td>
<td align="center" width="33%">📸<br><b>Foto + Nochmal drucken</b><br><sub>Bild vom fertigen Druck</sub></td>
</tr>
<tr>
<td align="center" width="33%">🪙<br><b>Vorab zahlen &amp; Preis aushandeln</b><br><sub>Haken, Guthaben oder Angebot</sub></td>
<td align="center" width="33%">📦<br><b>Archiv &amp; Statistik</b><br><sub>Suche, Gramm, Kosten pro Monat</sub></td>
<td align="center" width="33%">🌍<br><b>DE · EN · FR</b><br><sub>App und Status-Mails</sub></td>
</tr>
<tr>
<td align="center" width="33%">🧵<br><b>Spoolman</b><br><sub>Bestand, Farben, Preise</sub></td>
<td align="center" width="33%">🔄<br><b>Bambuddy</b><br><sub>Farben, Preise, Bestand</sub></td>
<td align="center" width="33%">💾<br><b>Sicherung per Knopf</b><br><sub>Herunterladen und wiederherstellen</sub></td>
</tr>
</table>

### Wer sieht was?

| 🧑‍🤝‍🧑 Für deine Freunde | 🛠️ Für dich (Werkstatt) |
|---|---|
| Link einfügen oder 3D-Datei hochladen, Filament, Farbe und Stückzahl wählen | Warteschlange mit Vorschau, Gewicht und Kosten, Filter und Suche |
| 3D-Vorschau und Prüfung, ob das Modell aufs Druckbett passt | Datei per Klick im Slicer öffnen, interne Notiz nur für dich |
| Status verfolgen, **Platz in der Warteschlange**, Mails auf Wunsch (pausierbar) | Status setzen, ablehnen mit Grund in einem Klick, Mail bei neuem Wunsch |
| **Rückfragen** am Auftrag stellen und beantworten | Rückfragen beantworten, die andere Seite bekommt eine Mail |
| Foto vom fertigen Druck sehen, **Nochmal drucken** mit einem Klick | Foto hochladen (geht mit der Mail „Gedruckt“ raus) |
| „Für dich gedruckt“ im Profil, optional Guthaben und Preis sehen | Vorab zahlen pro Freund, Guthaben aufladen, Statistik, Archiv |
| – | **Wartung** der Drucker mit Erinnerung und Verlauf |

### Alle Funktionen im Detail

<details open>
<summary><b>📥 Wünsche einreichen</b></summary>

- 🔗 **Aufträge per Link oder Datei:** Link zu Printables, MakerWorld oder Thingiverse oder eigene STL-, 3MF- oder STEP-Dateien, auch mehrere pro Auftrag (mit Auswahl, welche in den Preis zählen). Titel und Vorschaubild werden automatisch geholt: bei Printables ohne Zusatz, bei Thingiverse und Cults3D mit eigenem kostenlosem Zugang (siehe [Anleitung](#optional-vorschau-für-thingiverse-und-cults3d)). **MakerWorld sperrt den automatischen Abruf**: Dort gibst du Titel und Bild selbst an (aufklappbar im Formular). Als abschaltbaren Versuch kann die Werkstatt den Abruf über die Modell-Schnittstelle einschalten (Einstellungen → Verbindungen → Link-Vorschau); die Nutzungsbedingungen von MakerWorld erlauben das nicht, die Entscheidung liegt bei dir.
- 🧊 **3D-Vorschau im Browser:** Modell drehen, Maße ansehen, Prüfung, ob es aufs Druckbett passt. Auch STEP-Dateien aus CAD-Programmen werden direkt im Browser gelesen und vermessen.
- 🎨 **Filamente und Farben:** Du pflegst, was du da hast. Freunde wählen daraus oder sagen „Random“. Mit Preis pro kg gibt es eine Materialkosten-Schätzung.
- ✏️ **Eigene Aufträge ändern und löschen:** Solange ein Auftrag „neu“ ist, ändert der Freund Titel, Stückzahl und Filament oder löscht ihn. Die Werkstatt bekommt eine Meldung.

</details>

<details>
<summary><b>🛠️ Werkstatt-Alltag</b></summary>

- 📱 **Als App auf den Startbildschirm:** Auf Handy und Tablet zeigt die App nach der Anmeldung, wie das geht.
- 🖨️ **In Slicer öffnen:** Ein Klick im Auftrag öffnet die 3D-Datei direkt in OrcaSlicer, Bambu Studio oder Creality Print an deinem PC, bei mehreren Dateien fragt der Knopf, welche. Welche Knöpfe erscheinen, wählst du in den Einstellungen.
- 🖨️ **Creality K2 über Moonraker (optional):** Druckerstatus in der Warteschlange, geslictes G-code direkt aus dem Auftrag an den Drucker schicken und mit gewähltem CFS-Fach starten. Mit einer go2rtc-Kamera gibt es Livebild, Standbild und Zeitraffer im Auftrag (**Einstellungen → Drucker**).
- ❓ **Hilfe für Einsteiger:** Die Seite „So funktioniert’s“ erklärt neuen Freunden den Ablauf (FAQ, Hausregeln, Drucker). Texte und eine Begrüßung auf der Anmeldeseite passt du unter **Einstellungen → Werkstatt** an.
- 🔧 **Wartung der Drucker:** Aufgaben je Drucker mit Intervall in Tagen, sortiert nach **Überfällig**, **Steht an** und **Erledigt**, mit Verlauf und Erinnerung per Mail, ntfy oder Push (ab 8 Uhr, je Aufgabe abschaltbar). Für 38 Druckermodelle gibt es fertige Vorlagen mit Richtwerten. Nur die Werkstatt sieht die Seite.
- ✅ **Druckplatten im Blick:** Hinterlegte G-code-Dateien stehen in einer klappbaren Liste und werden als gedruckt abgehakt, von Hand oder über Moonraker.
- 📦 **Archiv mit Suche:** Gedruckte und abgelehnte Aufträge wandern nach einer einstellbaren Frist oder per Knopf (auch mehrere auf einmal) ins Archiv. Dort findest du sie über die Suche nach Titel, Datei oder Freund und über einen Zeitraum wieder.
- 📈 **Statistik:** Für dich Aufträge, Gramm und Materialkosten pro Monat, beliebte Filamente und Farben, Wartezeit und Ablehnungsgründe. Jeder Freund sieht seine eigenen Zahlen im Profil.
- 🎨 **Eigenes Aussehen:** Unter Einstellungen → Werkstatt gibst du deiner Werkstatt einen **eigenen Namen** und wählst eines von **neun Designs** mit eigenem Layout, hell und dunkel: Werkstatt, Wald, Blueprint, Glas, Aurora, Panel, Terminal, Zeitung und Pop. Name, Akzentfarbe, Schrift und Logo-Farbe kommen auch in die **Status-Mails** (mit Klartext-Fassung), damit sie erkennbar von deiner Werkstatt kommen.

</details>

<details>
<summary><b>📣 Status und Kontakt</b></summary>

- 📊 **Klarer Status:** Eingereicht → Geplant → Gedruckt (danach entweder Abholung → Abgeholt, oder bei Versand Unterwegs → Zugestellt mit Sendungsnummer), oder Abgelehnt mit Grund, als Ablauf-Leiste mit Sechsecken und einem Filament-Faden, der von Schritt zu Schritt dicker wird. Auf Wunsch per E-Mail, jederzeit pausierbar. Freunde sehen ihren Platz in der Warteschlange.
- 📦 **Versand oder Abholung:** Nach „Gedruckt“ folgen beim Versand **Unterwegs** und **Zugestellt**. Beim Setzen auf „Unterwegs“ trägst du eine Sendungsnummer oder einen Verfolgungs-Link ein, der Freund bekommt ihn in der Mail und sieht ihn im Auftrag. Wer abholt, bekommt von der Werkstatt zwei bis vier Zeitfenster, wählt eines, und du markierst den Auftrag danach als abgeholt.
- 💬 **Rückfragen am Auftrag:** Freund und Werkstatt schreiben sich direkt am Auftrag, die andere Seite bekommt eine Mail. Dazu ein gemeinsamer Hinweis mit Verlauf (wer hat wann was geändert) und eine interne Notiz, die nur du siehst.
- 🔄 **Filamente aus Bambuddy (optional):** Sorten, Farben, Kilopreise und Bestand per Knopf oder im Intervall aus deinem [Bambuddy](https://wiki.bambuddy.cool) abgleichen; leere Farben verschwinden, niedriger Bestand wird markiert (**Einstellungen → Verbindungen** und **Filamente**, API-Schlüssel mit „Read Status“ genügt). Bei anderer Währung rechnet die App mit Referenzkursen von Frankfurter um.
- 🔌 **Schnittstelle (API) mit Token:** Ein Skript am Drucker kann Aufträge auf „Geplant“ oder „Gedruckt“ setzen und den gemessenen Verbrauch pro Filament und Farbe melden. Der Freund sieht dann die echten Kosten statt der Schätzung. Tokens mit Berechtigungen legst du unter **Einstellungen → Vorschau & Slicer** an, siehe [API-Beschreibung](docs/API.md).
- 🔐 **Anmeldung per OpenID Connect (optional):** z. B. über Authentik, standardmäßig aus.
- 🧵 **Spoolman (optional):** Sorten (auch eigene wie „PLA Basic“), Farben, Bestand und Preise per Knopf oder im Intervall aus [Spoolman](https://github.com/Donkie/Spoolman) übernehmen; aufgebrauchte oder entfernte Farben sehen Freunde nicht mehr, Umbenennungen werden nachgezogen.
- 📬 **Mail oder Push bei neuem Wunsch:** Du bekommst Bescheid, sobald jemand etwas einreicht oder eine Rückfrage schreibt, per Mail und/oder als Push-Nachricht aufs Handy über [ntfy](https://ntfy.sh) (auch mit eigenem Server, siehe [Anleitung](#optional-push-nachrichten-über-ntfy)).
- 🔔 **Push im Browser:** Freunde und Werkstatt schalten Push je Gerät ein und bekommen Meldungen direkt aufs Handy oder in den Browser, ohne zusätzliche App. Braucht HTTPS; auf dem iPhone muss die App zum Home-Bildschirm hinzugefügt sein.
- 🔔 **Freunde wählen ihren Weg:** Im Profil richtet jeder Freund E-Mail, ntfy (Server der Werkstatt), Apprise oder Push im Browser ein und wählt, ob er jede Änderung, nur den Abschluss oder keine Status-Meldungen bekommt. Wer keinen Weg hat, sieht einen Hinweis, und du siehst ihn in der Freundesliste.
- 📸 **Foto vom fertigen Druck:** Der Freund sieht es im Auftrag und bekommt es mit der Mail „Gedruckt“. Mit **„Nochmal drucken“** bestellt er dasselbe mit einem Klick erneut.

</details>

<details>
<summary><b>💶 Geld</b></summary>

- 💶 **„Für dich gedruckt“:** Jeder Freund sieht im Profil, wie viele Teile du für ihn gedruckt hast und was das Material ungefähr gekostet hat. Du siehst die Summe pro Person in der Freundesliste. Nur damit niemand raten muss.
- ☕ **Trinkgeld-Knopf:** Trag deinen PayPal.me- oder Ko-fi-Link ein, dann sehen Freunde einen Knopf bei gedruckten Aufträgen. Die App selbst verarbeitet kein Geld.
- 🤝 **Preis aushandeln:** Du schickst ein Angebot, der Freund nimmt an oder macht einen Gegenvorschlag, du nimmst an oder bietest neu. Bis der Preis abgemacht ist, wird nicht gedruckt oder abgebucht. Praktisch bei großen Bestellungen.
- 💱 **Währung wählbar:** Euro, US-Dollar, Pfund, Franken und mehr, mit Kürzel (z. B. USD). Es wird nichts umgerechnet.
- 🪙 **Vorab zahlen (optional):** Du schaltest es pro Freund ein, wenn Filament-Kosten vor dem Druck beglichen werden sollen. Zwei Wege: ein Haken „bezahlt“ pro Auftrag oder ein Guthaben-Konto, das du aufladest und von dem jeder Auftrag bezahlt wird (abgelehnte werden zurückgebucht). Der Preis ist Filamentkosten plus Aufschlag in Prozent für Strom, Verschleiß und Ausschuss. Das Guthaben wird abgebucht, sobald du den Auftrag annimmst („Geplant“); ohne Zahlung lässt er sich nicht annehmen. Die Kostenschätzung im Auftrag (nur Material oder Gesamtkosten, einfach oder mit Strom, Arbeit und Wartung) übernimmst du mit einem Klick als Preis. Das Geld läuft außerhalb der App (bar, PayPal), sie rechnet und merkt sich nur den Stand.

</details>

<details>
<summary><b>🔒 Betrieb und Sicherheit</b></summary>

- 🎟️ **Nur auf Einladung:** Einladungslinks gelten 7 Tage und nur einmal. Konten lassen sich sperren, „Passwort vergessen“ läuft per Mail.
- ⚖️ **Faire Grenzen:** standardmäßig höchstens 50 offene Aufträge (einstellbar) und 500 MB 3D-Dateien pro Person.
- 🌍 **Deutsch, Englisch, Französisch:** Jeder wählt seine Sprache unten auf der Seite oder im Profil. Sie gilt für die ganze App und für die Status-Mails, die immer in der Sprache des Empfängers rausgehen.
- 📱 **Handy-tauglich:** als App auf dem Startbildschirm installierbar (PWA), mit hellem und dunklem Design.
- 📄 **Impressum und Datenschutz** direkt in der App, für Adress-Sammler unlesbar. Die Datenschutzseite ergänzt sich selbst, sobald ntfy, Apprise oder Push genutzt werden.
- 🍓 **Läuft fast überall:** fertiges Image für x86 und ARM64, also auch Raspberry Pi 4/5 mit 64-Bit-System. Rund 50 MB Arbeitsspeicher im Leerlauf, SQLite statt Datenbankserver, HTTPS optional.
- 💾 **Tägliche Sicherung** mit Prüffunktion, die letzten 14 bleiben liegen.
- 📦 **Systemsicherung per Knopf:** herunterladen und nach einer Neuinstallation wieder hochladen; 3D-Dateien auf Wunsch auf eigenem Laufwerk.
- 🔒 **Sicher eingestellt:** Schutz gegen SSRF beim Abruf von Vorschauen, CSP- und HSTS-Header, Bremse gegen Passwort-Raten, Container ohne Sonderrechte und mit schreibgeschütztem System. Der STEP-Leser läuft abgeschottet in einem Web Worker.

</details>

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Welches Tool passt zu dir?

Es gibt inzwischen drei freie, selbst gehostete Tools für Druckwünsche. Sie sind unterschiedlich groß, und jedes hat seinen Platz.

✅ ja · 🟡 mit Einschränkung · ➖ nicht vorhanden (bzw. in der README nicht erwähnt)

| | <img src="static/logo.svg" alt="" height="22" align="absmiddle"> **PleasePrintit** | [PrettyPleasePrint](https://github.com/danileau/prettypleaseprint) | [STL Quest](https://github.com/richardsolomou/stl.quest) |
|---|---|---|---|
| **🎯 Gedacht für** | **Freundeskreis**, ein Drucker | kleines Büro, ein Drucker | Hobby bis Druckfarm |
| **📥 Einreichen und vorbereiten** | | | |
| Wunsch per Link | Jeder Link; Titel und Bild automatisch bei Printables, Thingiverse, Cults3D (mit Token) | 🟡 nur Printables (abschaltbar) | fünf Seiten, u. a. MakerWorld |
| 3D-Vorschau | ✅ mit Druckbett-Check | ✅ | ✅ |
| In Slicer öffnen | ✅ Orca, Bambu Studio, Creality Print, ohne Zusatzprogramm | 🟡 nur mit Hilfsprogramm, das man installieren muss (PrusaSlicer, Orca, Bambu Studio, Elegoo, Cura) | ➖ |
| **💬 Zusammenarbeit** | | | |
| Rückfragen am Auftrag | ✅ | ✅ | ➖ |
| Interne Notiz nur für dich | ✅ | ➖ | 🟡 Notizen |
| Mails | ✅ neuer Wunsch, Status, Rückfragen, pausierbar | ✅ neuer Wunsch, Status, Kommentare, abschaltbar | 🟡 nur „fertig gedruckt“ |
| Push aufs Handy | ✅ über ntfy, auch eigener Server im Heimnetz | 🟡 nur Hinweise in der App | ➖ |
| Platz in der Warteschlange für Freunde | ✅ | ➖ | ➖ |
| Foto vom fertigen Druck | ✅ im Auftrag und in der Mail | ➖ | ➖ |
| Nochmal drucken | ✅ | ✅ | ➖ |
| **💶 Kosten und Planung** | | | |
| Materialkosten | ✅ pro Auftrag und pro Freund | ➖ | ➖ |
| Vorab zahlen (Haken oder Guthaben) | ✅ optional, pro Freund | ➖ | ➖ |
| Spoolman / Bambuddy | ✅ Import per Knopf | ➖ | ✅ Spoolman-Bestand, Druckmeldungen aus Bambuddy |
| Mehrere Drucker | 🟡 [Farm-Edition](https://github.com/neodk2004/pleaseprintit-farm) | ➖ | ✅ mit Auto-Zuteilung |
| **🔌 Anbindung** | | | |
| Schnittstelle (API) | ✅ Tokens mit Berechtigungen (lesen, Status und Verbrauch melden, Aufträge anlegen) und Webhooks, z. B. für Skripte am Drucker ([Beschreibung](docs/API.md)); noch ohne OpenAPI-Datei | ✅ vollständige JSON-Schnittstelle mit OpenAPI und Swagger, aber nur mit dem Sitzungs-Token (kein eigener Schlüssel, ohne Berechtigungen, 20 Minuten Leerlauf) | ✅ Tokens (nur lesen, lesen und schreiben, Slicer-Helfer), dazu Webhooks und MCP-Server |
| **🔒 Betrieb** | | | |
| Anmeldung | Einladung + Passwort, in der Farm auch SSO | Einladung, Passkeys, SSO | Einladung, SSO, 2FA |
| Sicherung | ✅ täglich, Download und Wiederherstellen in der Oberfläche | 🟡 von Hand nach Anleitung | ✅ automatisch |
| Raspberry Pi (ARM64) | ✅ | 🟡 nur x86 | ✅ |
| Server-Bedarf | **SQLite, ~50 MB RAM** | Postgres, ~1 GB RAM, HTTPS Pflicht | SQLite oder Postgres |
| Oberfläche | Deutsch, Englisch, Französisch | Englisch | Englisch, Französisch, Deutsch |
| Lizenz | MIT | AGPL-3.0 | AGPL-3.0 |

<sub>Stand November 2026 (Spoolman/Bambuddy und Sicherung: Dezember 2026), nach den Angaben in den READMEs der Projekte. Etwas falsch? Bitte ein Issue aufmachen.</sub>

**Was PleasePrintit bewusst nicht hat:** eine Programmierschnittstelle, Single Sign-on und mehrere Drucker (die beiden letzten gibt es in der Farm), echte Bezahlabwicklung (Zahlungsdienste, Bankdaten). Das hält die App klein: wenige Python-Dateien, die man an einem Abend durchgelesen hat, und ein Start mit einem Befehl.

| Du … | Dann passt |
|---|---|
| 🧑‍🤝‍🧑 druckst für **Freunde und Familie** und willst wissen, was es kostet | **PleasePrintit** |
| 🖨️ druckst für Freunde auf **mehreren Druckern**, willst Aufträge verteilen und hast schon SSO | **[PleasePrintit Farm](https://github.com/neodk2004/pleaseprintit-farm)** |
| 🏢 hast **einen Drucker im Büro**, willst am Auftrag diskutieren und hast schon SSO | **PrettyPleasePrint** |
| 🏭 betreibst **mehrere Drucker oder eine kleine Druckfarm** | **STL Quest** |

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Starten

Du brauchst Docker mit Compose. Das fertige Image gibt es für x86 und ARM64, es läuft also auch auf einem Raspberry Pi 4/5 mit 64-Bit-System.

```sh
git clone https://github.com/neodk2004/pleaseprintit.git
cd pleaseprintit
cp .env.example .env        # dann ADMIN_PASSWORD und SECRET_KEY ändern
mkdir -p data backups
sudo chown 1000:1000 data backups   # nur Linux: die App läuft im Container als Benutzer 1000
docker compose up -d
```

Compose lädt das fertige Image von `ghcr.io/neodk2004/pleaseprintit`. Lieber selbst bauen? Dann `docker compose up -d --build`.

Danach läuft die App unter `http://<dein-rechner>:8080` (anderer Port: `PORT` in der `.env`). Melde dich mit dem Namen **admin** und deinem `ADMIN_PASSWORD` an.

Für Swarm, Kubernetes oder ähnliche Umgebungen kann die Konfiguration auch als gemountete Datei injiziert werden. Setze `PLEASEPRINTIT_ENV_FILE` als Umgebungsvariable auf den Pfad der Datei. Sie enthält eine `KEY=VALUE`-Zeile je Einstellung; bereits gesetzte Umgebungsvariablen haben Vorrang. Werte gelten wörtlich, nur umschließende Anführungszeichen werden entfernt. Kommentare (ganze Zeile oder ` #` hinter dem Wert) und ein optionales `export ` werden unterstützt; leere Umgebungsvariablen zählen als nicht gesetzt.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Nur mit dem fertigen Image (ohne Git)

Das Image liegt als [Package auf GitHub](https://github.com/neodk2004/pleaseprintit/pkgs/container/pleaseprintit) unter `ghcr.io/neodk2004/pleaseprintit`. Es ist öffentlich, ein Login ist nicht nötig. Den Quellcode brauchst du nicht, zwei Dateien reichen:

```sh
mkdir pleaseprintit && cd pleaseprintit
curl -fsSLO https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/compose.yaml
curl -fsSL -o .env https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/.env.example
nano .env                   # ADMIN_PASSWORD und SECRET_KEY ändern
mkdir -p data backups
sudo chown 1000:1000 data backups   # nur Linux
docker compose up -d
```

Compose holt das passende Image für deinen Rechner (x86 oder ARM64) selbst. Die App und die tägliche Sicherung laufen dann genau wie oben.

**Nur kurz ausprobieren?** Ein einzelner Befehl genügt, allerdings ohne tägliche Sicherung:

```sh
docker run -d --name pleaseprintit -p 8080:8000 \
  -e ADMIN_PASSWORD=dein-passwort -e SECRET_KEY=lange-zufallszeichenkette \
  -v pleaseprintit-data:/data ghcr.io/neodk2004/pleaseprintit:latest
```

**Welche Version?** Das Image gibt es mit mehreren Tags:

| Tag | Bedeutung |
|---|---|
| `latest` | immer der neueste Stand, bei jeder Änderung aktualisiert |
| `1.0` | bleibt bei Version 1.0, bekommt aber Fehlerbehebungen (1.0.1, 1.0.2 …) |
| `1.0.0` | genau diese Version, ändert sich nie |

Wer lieber selbst entscheidet, wann ein Update kommt, ersetzt in der `compose.yaml` beide Male `:latest` durch z. B. `:1.0`. Alle Versionen stehen unter [Releases](https://github.com/neodk2004/pleaseprintit/releases).

**Update:** `docker compose pull && docker compose up -d`. Die Daten in `./data` bleiben dabei erhalten.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Alternative: mit Dockhand

Ist [Dockhand](https://dockhand.pro) im Einsatz, braucht es kein Terminal:

1. **Zugang für GitHub (nur bei privatem Repo):** Auf GitHub unter *Settings → Developer settings → Fine-grained tokens* einen Token anlegen. Nur dieses Repo freigeben, Recht *Contents: Read-only*. In Dockhand beim Repo unter *Zugangsdaten* hinterlegen (Benutzer = GitHub-Name, Passwort = Token).
2. **Stack anlegen:** *Stacks → Aus Git*, Repo-Adresse eintragen, Branch `main`, Compose-Datei `compose.dockhand.yaml`, **„Images beim Bereitstellen bauen“ einschalten**.
3. **Stack-Variablen:**

   | Variable | Pflicht | Hinweis |
   |---|---|---|
   | `ADMIN_PASSWORD` | ja | als *Secret* markieren |
   | `SECRET_KEY` | ja | lange Zufallszeichenkette, als *Secret* markieren |
   | `PORT` | nein | Standard `8080` |
   | `PUBLIC_URL` | nein | nur hinter einem HTTPS-Proxy; ohne sie keine „Passwort vergessen“-Mails |
   | `TZ` | nein | Standard `Europe/Berlin` |
   | `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | nein | für Status-Mails, Passwort als *Secret* |
   | `OIDC_…`, `LOCAL_LOGIN` | nein | Anmeldung per OpenID Connect (siehe unten), `OIDC_CLIENT_SECRET` als *Secret* |
   | `PLEASEPRINTIT_ENV_FILE` | nein | Pfad zu einer injizierten Env-Datei mit zusätzlicher Konfiguration; gesetzte Umgebungsvariablen haben Vorrang |

4. **Deploy.** Die App läuft dann unter `http://<dein-rechner>:8080` bzw. unter dem gewählten `PORT`.

Bei dieser Variante liegen die Daten und Sicherungen in Docker-Volumes (`<stack>_data`, `<stack>_backups`) statt in Ordnern, `chown` ist nicht nötig. Updates holt Dockhand per Sync oder Webhook.

> [!CAUTION]
> **Volumes beim Löschen des Stacks nicht mitlöschen, sonst sind die Daten weg.**

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Erste Schritte als Admin

1. Unter **Einstellungen** dein Druckbett, deine Filamente und das Impressum eintragen.
2. Unter **Freunde** für jeden Freund auf **Einladungslink erzeugen** klicken und ihm den Link schicken. Ein Link gilt 7 Tage und nur einmal.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Optional: Vorschau für Thingiverse und Cults3D

Printables funktioniert ohne Zusatz. Thingiverse und Cults3D sperren den Abruf ihrer Webseiten. Mit einem eigenen, kostenlosen Zugang holt die App Titel und Bild über deren offizielle Schnittstellen. Das richtest du **einmal als Betreiber** ein, deine Freunde brauchen nichts.

**Thingiverse**
1. Auf [thingiverse.com/developers](https://www.thingiverse.com/developers) anmelden und eine App anlegen (Name und kurze Beschreibung genügen).
2. Den **App-Token** der App kopieren.
3. In PleasePrintit: **Einstellungen → Vorschau & Slicer → Link-Vorschau** → bei „Thingiverse: App-Token“ einfügen → **Speichern**.

**Cults3D**
1. In deinem Cults3D-Konto (Bereich API) einen **API-Schlüssel** erzeugen.
2. In PleasePrintit: **Einstellungen → Vorschau & Slicer → Link-Vorschau** → „Cults3D: Nickname“ (dein Benutzername) und „Cults3D: API-Schlüssel“ einfügen → **Speichern**.

Die Werte werden **verschlüsselt** gespeichert (der Schlüssel dazu wird aus deinem `SECRET_KEY` abgeleitet) und nie wieder angezeigt. Ein leeres Feld lässt den gespeicherten Wert unverändert, „Entfernen“ löscht ihn. Änderst du den `SECRET_KEY`, musst du die Zugänge neu eingeben. Alternativ setzt du `THINGIVERSE_TOKEN`, `CULTS3D_USER` und `CULTS3D_KEY` in der `.env`, das hat Vorrang. Ohne Zugang bleibt es beim Fallback: Der Freund gibt Titel und Bild beim Einreichen selbst an.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Optional: Push-Nachrichten über ntfy

Statt oder zusätzlich zur Mail schickt PleasePrintit dir eine Push-Nachricht aufs Handy, sobald ein Freund einen Druckwunsch einreicht oder eine Rückfrage schreibt. Das läuft über [ntfy](https://ntfy.sh), entweder über ntfy.sh oder über deinen eigenen ntfy-Server (auch im Heimnetz, z. B. `http://192.168.1.5:8081/druck`). Ein SMTP-Zugang ist dafür nicht nötig.

1. In der ntfy-App (Android, iOS oder Web) ein Thema abonnieren, z. B. `druck`. Bei ntfy.sh ist das Thema öffentlich, nimm dort einen schwer zu erratenden Namen.
2. In PleasePrintit: **Einstellungen → Benachrichtigungen → Push-Nachricht über ntfy** → bei „Adresse des Themas“ die volle Adresse eintragen, z. B. `https://ntfy.example.org/druck`.
3. Ist dein Thema geschützt, bei „Zugang“ einen **Zugangstoken** (`tk_…`, in ntfy unter Konto → Zugangstoken) oder `benutzer:passwort` eintragen. Der Zugang braucht Schreibrecht auf das Thema.
4. **Speichern**, dann **Testnachricht senden**. Klappt es nicht, steht der Grund direkt darüber, z. B. `HTTP Error 403: Forbidden` bei falschem Zugang.

Die Nachricht nennt den Auftrag, Filament und Stückzahl (bei Rückfragen den Text). Ein Tipp darauf öffnet den Auftrag. Mit gesetzter `PUBLIC_URL` zeigt sie auch das App-Symbol. Der Zugang wird wie die Link-Vorschau-Zugänge **verschlüsselt** gespeichert und nie wieder angezeigt. Alternativ setzt du `NTFY_TOKEN` in der `.env`, das hat Vorrang. Mit „Push-Nachrichten pausieren“ bleibt alles gespeichert, es geht aber nichts raus. Ein leeres Adressfeld schaltet ntfy ab.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Optional: Anmeldung per OpenID Connect

Wer schon einen Anbieter wie Authentik betreibt, kann sich darüber anmelden. Ohne `OIDC_ISSUER` ist die Funktion komplett abgeschaltet.

1. Beim Anbieter eine vertrauliche Anwendung anlegen, Rückleit-Adresse `https://druck.example.de/sso/callback`.
2. In der `.env` eintragen und `docker compose up -d` ausführen:

```dotenv
OIDC_ISSUER=https://auth.example.org/application/o/pleaseprintit/
OIDC_CLIENT_ID=...
OIDC_CLIENT_SECRET=...
OIDC_NAME=Authentik
PUBLIC_URL=https://druck.example.de
```

Neue Konten brauchen weiterhin eine Einladung, bestehende Konten lassen sich im Profil verknüpfen, und `admin` meldet sich mit seinem Passwort an.

| Einstellung | Standard | Wirkung |
|---|---|---|
| `LOCAL_LOGIN` | `true` | `false`: nur noch Anmeldung per OIDC, auch für die Werkstatt. Braucht eine `admin`-Gruppe in `OIDC_GROUP_MAPPING`, sonst startet die App nicht. Vorher die Anmeldung als Werkstatt per OIDC ausprobieren. |
| `OIDC_AUTO_CREATE_USERS` | `false` | `true`: Konten ohne Einladung anlegen |
| `OIDC_AUTOLOGIN` | `false` | `true`: direkt zum Anbieter weiterleiten (`/?autologin=0` zeigt die Anmeldeseite) |
| `OIDC_SCOPES` | `openid profile` | durch Leerzeichen getrennt, `openid` ist Pflicht |
| `OIDC_GROUP_MAPPING` | leer | Gruppen aus dem ID-Token, z. B. `'{"admin":["ppp-admins"],"user":["ppp-users"]}'`. Mit Zuordnung kommt nur rein, wer in einer der Gruppen ist. |

Auch bei `LOCAL_LOGIN=false` braucht es `ADMIN_PASSWORD`, um Sicherungen herunterzuladen oder zurückzuspielen.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Von außen erreichbar machen

Stell die App hinter einen Reverse Proxy mit HTTPS, z. B. Nginx Proxy Manager, Caddy oder Traefik, und trag die Adresse als `PUBLIC_URL` in die `.env` ein. Ist der Proxy da, kann der Port in `compose.yaml` auf `127.0.0.1:${PORT:-8080}:8000` beschränkt werden.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Daten und Sicherung

- Alle Daten liegen in `./data` (Datenbank, Vorschaubilder, 3D-Dateien).
- Der `backup`-Container legt täglich eine Sicherung in `./backups` ab, die letzten 14 bleiben.
- Sofort sichern: `docker compose run --rm backup python backup.py --once`
- Sicherung prüfen: `docker compose run --rm backup python backup.py --check /backups/<datei>.tar.gz`
- Wiederherstellen: App stoppen, Archiv nach `./data` auspacken, App starten.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Update

```sh
git pull
docker compose pull
docker compose up -d
```

Wer selbst baut, nimmt stattdessen `git pull && docker compose up -d --build`.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Tests

<details>
<summary>Tests lokal ausführen</summary>

```sh
pip install -r requirements.txt
python test_app.py && python test_models.py && python test_preview.py && python test_i18n.py
```

</details>

Bei jedem Push laufen die Tests, die Prüfung der Compose-Dateien und ein Probestart des Docker-Images auf x86 und ARM64 automatisch über GitHub Actions. Sind alle grün, wird das fertige Image auf ghcr.io aktualisiert. Dependabot meldet einmal pro Woche veraltete Abhängigkeiten.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Mitmachen

- 🐞 **Fehler gefunden oder eine Idee?** Einfach ein [Issue](https://github.com/neodk2004/pleaseprintit/issues) aufmachen, gern auf Deutsch oder Englisch.
- 💬 **Fragen, Erfahrungen oder einfach Hallo sagen?** In den [Discussions](https://github.com/neodk2004/pleaseprintit/discussions) erzählst du, wie du PleasePrintit nutzt, und tauschst dich mit anderen aus.
- 🔐 **Sicherheitslücke?** Bitte nicht öffentlich, sondern wie in [SECURITY.md](SECURITY.md) beschrieben melden.
- 📝 **Was ist neu?** Alle Änderungen pro Version stehen in [CHANGELOG.md](CHANGELOG.md).
- 🤖 **Mit KI-Agenten am Code arbeiten?** Aufbau, Befehle und Regeln stehen in [AGENTS.md](AGENTS.md).
- ⭐ **Gefällt dir das Projekt?** Ein Stern hilft anderen, es zu finden. Wer mag, gibt auf [Ko-fi](https://ko-fi.com/E8R028M0YO) einen Kaffee aus.

<p align="right"><a href="#readme">↑ Nach oben</a></p>

## Lizenz

[MIT](LICENSE): frei nutzbar, veränderbar und weitergebbar, solange der Lizenzhinweis erhalten bleibt.
