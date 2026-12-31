# Änderungen

🇬🇧 [English version](CHANGELOG.en.md)

Alle wichtigen Änderungen an PleasePrintit. Versionen folgen [Semantic Versioning](https://semver.org/lang/de/), das fertige Image gibt es unter `ghcr.io/neodk2004/pleaseprintit`.

## [Unreleased]

### Neu
- **Abholung:** Nach „Gedruckt“ kann die Werkstatt statt des Versands zwei bis vier Abholzeiten vorschlagen. Der Freund wählt eine, die Werkstatt markiert den Auftrag danach als abgeholt.
- **Abholung und Schnittstelle (API):** Der Webhook meldet auch „Abholung“ und „Abgeholt“. Ein Auftrag in der Abholung lässt sich über die API nicht mehr zurücksetzen.
- **Screenshots beim Installieren:** Chrome zeigt beim Installieren der App jetzt einen ausführlichen Dialog mit Bildern von Warteschlange und Auftrag, je zwei für Computer und Handy (mit Demodaten).

### Geändert
- **Push im Browser:** Die eigene Umsetzung ist durch die aus Upstream 1.19.0 ersetzt. Bereits angemeldete Geräte und der Absenderschlüssel werden beim ersten Start übernommen, Push muss nicht neu eingeschaltet werden.
- **Vorschaubild vergrößern:** Fährt man in der Auftragsliste mit der Maus über ein Vorschaubild, erscheint es groß und unbeschnitten daneben.

### Behoben
- **App-Manifest:** Chrome meldet keine Warnung mehr zu den Icons. Jedes Icon steht einzeln als normales und als zuschneidbares Icon („maskable“) im Manifest, dazu kommt eine feste App-Kennung. Die installierte App startet nicht mehr mit oranger Titelleiste, sondern in der Grundfarbe des Designs.

## [1.23.0] – 2026-12-31

### Hinzugefügt

- **Konfiguration aus einer injizierten Datei:** Mit `PLEASEPRINTIT_ENV_FILE` lädt die App eine Env-Datei aus einem Mount. Das eignet sich für Swarm, Kubernetes und ähnliche Umgebungen; gesetzte Umgebungsvariablen haben Vorrang. Danke an @mikesir87 (#44, #45).

## [1.22.0] – 2026-12-29

### Hinzugefügt
- **Wartung der Drucker:** Neue Seite für die Werkstatt mit Aufgaben je Drucker und Intervall in Tagen, aufgeteilt in Überfällig, Steht an und Erledigt, mit Fortschrittsbalken, Notizen und Verlauf. Fällige Aufgaben meldet die App einmal per Mail, ntfy oder Push (ab 8 Uhr, je Aufgabe abschaltbar). Vorlagen mit Richtwerten für 38 Druckermodelle, Filter nach Drucker, Löschen durch Gedrückthalten.

## [1.21.1] – 2026-12-23

### Hinzugefügt
- **Schnittstelle (API) mit Token:** Programme wie ein Skript am Drucker können einen Auftrag über `POST /api/v1/orders/{id}/status` (oder über den G-code-Dateinamen) auf „Geplant“ oder „Gedruckt“ setzen und den **gemessenen Verbrauch** pro Filament und Farbe in Gramm melden. Der Freund sieht dann **Kosten (gemessen)** statt der Schätzung, schon in der Statusmeldung. Tokens mit Berechtigungen legt die Werkstatt unter Einstellungen → Vorschau & Slicer an; gespeichert wird nur ein Fingerabdruck, der Token erscheint einmal und lässt sich widerrufen. Er gilt nur im Header `Authorization: Bearer …`, nie als Anmeldung für die Weboberfläche, und die Preis- und Zahlungsregeln gelten auch hier. Eine Beschreibung für Entwickler steht in [docs/API.md](docs/API.md).
- **Aufträge lesen (API):** Mit der neuen Berechtigung `orders:read` liefern `GET /api/v1/orders` (mit Filter und Seiten) und `GET /api/v1/orders/{id}` die Warteschlange, damit ein Skript am Drucker weiß, was als Nächstes dran ist. Nie enthalten sind E-Mail-Adressen, die interne Notiz und Zahlungen.
- **„Druck läuft“ und „fehlgeschlagen“ (API):** Ein Drucker kann neben „Geplant“ und „Gedruckt“ auch `druckt` und `fehlgeschlagen` (mit Grund) melden. Das ist nur ein Druckstand am Auftrag: Der Status bleibt „Geplant“, Freund und Werkstatt sehen ihn im Auftrag, bei einem Fehldruck bekommt die Werkstatt eine Meldung.
- **Fehldrucke zählen als Verbrauch, ohne berechnet zu werden:** Verbrauch, der mit `fehlgeschlagen` gemeldet wird, kostet den Freund nichts, erscheint aber bei der Werkstatt im Auftrag und in der Statistik („Fehldrucke“). `GET /api/v1/usage` liefert den gesamten gemessenen Verbrauch für Programme, die das Filament führen.
- **Webhook:** Die Werkstatt trägt unter Einstellungen → Vorschau & Slicer eine Adresse ein, z. B. für eine Heimautomatisierung. Die App meldet dorthin neue Aufträge, Statuswechsel, Druckstand und Kommentare, signiert mit einem Geheimnis. Schlägt die Zustellung fehl, wird etwa 22 Stunden lang weiter versucht, auch nach einem Neustart. Mit Testnachricht und Liste der letzten Zustellungen.
- **Aufträge anlegen (API):** Mit `orders:create` legt `POST /api/v1/orders` einen Auftrag per Link an, für einen Freund oder die Werkstatt. Ohne Link entsteht ein Platzhalter, an den die Werkstatt die Datei später hängt. Filament, Farbe und das Kontingent des Freundes werden wie im Formular geprüft.
- Die Beschreibung für Entwickler ([docs/API.md](docs/API.md)) ist um alles Neue erweitert.

### Behoben
- **Update von 1.20.0:** Wer die kurzzeitig veröffentlichte 1.20.0 installiert hatte, bekam nach dem Update auf 1.21.0 auf der Startseite einen Fehler („no such column: failed“). Die fehlenden Spalten in der Verbrauchstabelle werden jetzt beim Start nachgerüstet, vorhandene Daten bleiben erhalten.

## [1.19.1] – 2026-12-22

Idee und erste Umsetzung von ckaczor (PR #42), danke!

### Hinzugefügt
- **Hinweis für die Werkstatt:** Freunde können beim Einreichen und später in den Details des Auftrags, auch nach einer Ablehnung, einen optionalen Hinweis ergänzen. Die Werkstatt darf ihn ebenfalls ändern. Jede Änderung bleibt in einem Verlauf stehen, mit Verfasser, Zeitpunkt und dem früheren Wortlaut; die andere Seite wird benachrichtigt. Beim Neu-Einreichen ziehen Hinweis und Verlauf mit um, beim Wiederholen der Hinweis.

## [1.19.0] – 2026-12-18

Idee von elpatron68 (Push-Nachrichten direkt in der App), danke!

### Hinzugefügt
- **Push im Browser (Web Push):** Freunde schalten im Profil Push für ein Gerät ein und bekommen Statusänderungen und Nachrichten der Werkstatt als Benachrichtigung, ohne zusätzliche App und ohne Konto bei einem Dienst. Die Werkstatt schaltet es unter Einstellungen → Benachrichtigungen ein und bekommt neue Druckwünsche, Kommentare und Gegenvorschläge, mit eigenem Pausenschalter. Pause und Meldungsstufe des Freundes gelten auch für Push.
- Es läuft ohne neue Abhängigkeit und ohne Einrichtung: die Verschlüsselung (RFC 8291) und die Absenderkennung (VAPID) nutzen `cryptography`, der Schlüssel entsteht von selbst und liegt verschlüsselt in der Datenbank. Gesendet wird nur an die Push-Dienste von Google, Mozilla, Apple und Microsoft.
- Voraussetzung: HTTPS (`PUBLIC_URL`). Auf dem iPhone und iPad ab iOS 16.4 muss die App zuerst zum Home-Bildschirm hinzugefügt sein.
- Die Datenschutzseite hängt einen Absatz an, sobald ein Freund Push nutzt.

### Behoben
- Die Weiterleitung nach der Anmeldung lässt Adressen mit Host jetzt ausdrücklich nicht zu (zusätzliche Absicherung, die Prüfung davor griff schon).

## [1.18.2] – 2026-12-16

Beiträge von elpatron68 (Vorschaubild, Cache, Log), danke!

### Geändert
- **G-code-Dateien im Log:** Löscht oder ersetzt die Werkstatt eine G-code-Datei, steht das mit Auftrag, Dateiname und Zeitpunkt im Container-Log (`docker compose logs app`).

### Behoben
- **Vorschaubild ersetzen:** Hat ein Auftrag schon ein Foto vom fertigen Druck, kann die Werkstatt es mit dem neuen Vorschaubild gleich mit ersetzen (Häkchen, vorausgewählt). Bisher zeigte der Auftrag weiter das alte Foto.
- **Vorschaubild ersetzen:** Ein neu hochgeladenes Vorschaubild erscheint sofort, statt dass der Browser weiter das alte aus dem Zwischenspeicher zeigt.
- **Nach Updates sofort aktuell:** CSS und Skripte bekommen ihren Stand in die Adresse, deshalb zeigen Browser und installierte App nach einem Update gleich das neue Aussehen statt das alte aus dem Cache.

### Sicherheit
Bitte aktualisieren. Gemeldet und mit Korrekturen geliefert von bucketphobia, danke!
- Der Schutz gegen fremde Seiten, die Formulare abschicken, gilt jetzt für alle Formulare, auch vor der Anmeldung und direkt danach.
- Anmeldung, Einladung, „Passwort vergessen“ und Passwort-Bestätigung zählen Fehlversuche getrennt.
- Gespeicherte Dateiverweise können nichts außerhalb der Datenordner löschen oder verschieben. Zeilenumbrüche in Dateinamen und im ntfy-Token stören nicht mehr.
- Neue Einladungs- und Passwort-Codes haben acht Zeichen, offene Codes mit fünf Zeichen bleiben gültig.
- Ein neuer Passwort-Link macht ältere ungültig. Ein Zurücksetzen meldet andere Geräte ab.
- Anmeldungen per OpenID Connect mit Gruppenzuordnung gelten 24 Stunden.
- **Passwort-Mails gibt es nur noch mit gesetzter `PUBLIC_URL`.** Ohne sie legt die Werkstatt den Link unter „Freunde“ an.

Nach dem Update meldet ein vorher geöffnetes Formular einmal „Seite ist veraltet“. Skripte, die sich ohne Token anmelden, funktionieren nicht mehr.

## [1.18.1] – 2026-12-15

### Neu
- **Anmeldung per OpenID Connect (optional):** z. B. mit Authentik, aus der Farm-Edition übernommen. Ohne `OIDC_ISSUER` bleibt alles wie bisher. Dazu nur-OIDC-Anmeldung, Konten ohne Einladung, automatische Weiterleitung und Rollen aus Gruppen. Die Einstellungen dazu hat bucketphobia beigetragen, danke!

### Geändert
- Die Suche in der Auftragsliste ist als Suchbereich ausgezeichnet.

### Behoben
- Ungültige Eingaben führen nicht mehr zu Serverfehlern: keine echten Zahlen in Einstellungen und Guthaben, riesige oder fremdartige Ziffern in IDs und Stückzahlen, Daten mit fremden Ziffern, fehlerhafte Links bei Aufträgen und Einstellungen, beschädigte 3MF-Dateien und fehlerhafte Fach- oder G-code-Werkzeugnummern. Sehr große IDs in Adressen zeigen die Seite „nicht gefunden“.
- Bei einem Serverfehler zeigt die Seite eine Referenznummer, die zum Eintrag im Protokoll passt.
- Gleichzeitige G-code-Uploads können das Limit je Auftrag nicht mehr überschreiten, abgelehnte Dateien werden entfernt.
- Ein von Hand zurückgenommener G-code-Haken bleibt, auch wenn die Kamera gleichzeitig „fertig“ meldet.
- Auftragsseite: Livebild, Foto vom fertigen Druck und Zeitraffer reservieren ihren Platz schon vor dem Laden, der Zeitraffer zeigt ein Vorschaubild.
- Profil: Das Speichern der Benachrichtigungen funktioniert nach einer Testnachricht wieder.

### Sicherheit
- Zusätzliche Schutz-Header im Browser (COOP, CORP, Permissions-Policy), beim Abmelden wird der Browser-Cache dieser Seite geleert.
- Die Fehlerbehandlung, die Schreibsperren und der Feinschliff stammen aus Beiträgen von bucketphobia zur Farm-Edition, danke!

### Hinweis zum Update
- Drei neue Python-Pakete (Authlib, joserfc, Requests) sind im Image enthalten. Wer selbst baut: `docker compose up -d --build`.
- Der Healthcheck in `compose.yaml` ruft jetzt `/?autologin=0` auf. Das brauchst du nur, wenn du `OIDC_AUTOLOGIN` nutzt.

## [1.17.2] – 2026-12-13

### Neu
- **„So funktioniert’s“:** Eine Hilfeseite für Einsteiger, auch ohne Anmeldung lesbar, mit den Reitern FAQ, Hausregeln und Der Drucker (eigener Text, Tabelle mit technischen Daten, größte Druckgröße, vorrätige Filamente). Alle Texte sind unter **Einstellungen → Werkstatt** anpassbar, Adressen werden anklickbar. Die Idee stammt von der Einstiegsseite von elpatron68, danke!
- **Startkarte und Begrüßung:** Neue Freunde sehen drei Schritte zum ersten Druck. Auf der Anmeldeseite kann die Werkstatt eine eigene Begrüßung zeigen.
- **G-code „Gedruckt“:** Jede Datei lässt sich als gedruckt abhaken. Meldet der Drucker über Moonraker „fertig“, passiert das von selbst.
- **Demo-Modus (`DEMO=1`):** für eine öffentliche Vorführung. Aufträge lassen sich ansehen und bearbeiten, Einstellungen, Mail, Links und neue Konten sind gesperrt.

### Geändert
- **G-code-Liste:** kompakt und einklappbar, jede Datei einzeln per Titel. Die Fach-Auswahl bleibt auch bei mehreren Werkzeugen lesbar. Danke an elpatron68 für Vorschlag und Vorlage.
- **G-code „Gedruckt“:** Der Haken steht jetzt sichtbar vor jeder Datei, auch in der zugeklappten Zeile.
- **Einstellungen:** „Werkstatt“ hat eine zweite Reiterreihe: Allgemein, Begrüßung und Hilfe, Preise und Zahlung, Sicherung.
- **Trennzeichen:** „--“ statt Mittelpunkt, in Überschriften, Texten und E-Mails.
- **Design „Glas“:** echtes Milchglas mit gesättigten, halbtransparenten Flächen über einer Wellengrafik, hell und dunkel.
- **Bedienung:** Die zweite Reiterreihe ist als Unterebene erkennbar, die Design-Auswahl zeigt Kacheln mit Farbmuster, Nebenknöpfe wirken nicht mehr gesperrt.

### Behoben
- **Terminal, Wald, Blueprint:** abgeschnittene Menüpunkte, Filter und Beschriftungen.
- **Zeitung:** Ziffern stehen auf einer Linie.
- **Aurora:** größere Icons in der Navigation, passender Radius am Dateityp-Schild.
- **Panel:** Logo, Name und Werkstatt-Schild zentriert.
- Die führende Null neben den Überschriften ist weg.

## [1.16.0] – 2026-12-11

### Neu
- **Mehrere G-code-Dateien je Auftrag:** Die Werkstatt hinterlegt beliebig viele geslicte G-code-Dateien an einem Auftrag (z. B. eine je Druckplatte, bis zu 20), lädt sie herunter, ersetzt sie über den gleichen Dateinamen oder entfernt sie einzeln. Jede Datei wird für sich an den Drucker gesendet und merkt sich ihre eigene Spulenzuordnung im CFS.
- **Datenschutzseite passt sich an:** Nutzt die Werkstatt ntfy (für Freunde oder für sich) oder hat ein Freund eine Apprise-Adresse eingetragen, hängt die Datenschutzseite automatisch einen passenden Absatz an den eigenen Text an (Deutsch, Englisch, Französisch). Beim Eintragen im Profil und in den Einstellungen steht ein Hinweis dazu, und der Profiltext „Was gespeichert wird“ nennt jetzt auch ntfy-Thema und Apprise-Adresse.

### Geändert
- **Statistik:** Leere Monate entfallen. Frühere Jahre erscheinen als eine Zeile „Total 2025“, das laufende Jahr nach Monaten. Das gilt auch im Profil.
- **Oberfläche nachpoliert:** Auf der Auftragsseite steht „Nächster Schritt“ über den 3D-Dateien, nur „Annehmen“ ist kräftig orange, Nebenaktionen sind gedämpft. Kleine Überschriften sind in normaler Schreibweise, die Auswahlpunkte im Profil stehen bündig, die Anmeldeseite hat eine breitere Überschrift, und der Hinweis „keine Meldungen“ ist eine Zeile und fehlt im Profil.
- **Abhängigkeiten:** `apprise` 2.4.0 und `cryptography` 51.0.1 (Dependabot, #36 und #37), geprüft mit `pip-audit`.
- **Größenprüfung beim Hochladen:** Modelle, die nur gedreht aufs Druckbett passen, werden nicht mehr abgelehnt. 3MF-Projekte aus dem Slicer (Bambu Studio, OrcaSlicer) mit mehreren Platten werden Platte für Platte geprüft statt als ein großer Block. Passt das Ganze nicht, aber jedes Teil einzeln, gibt es nur einen Hinweis, und die Werkstatt entscheidet.

### Behoben

## [1.15.0] – 2026-12-09

### Neu
- **Benachrichtigungen für Freunde (Idee von elpatron68, #32):** Im Profil richtet jeder Freund ein, wie wir ihn erreichen: per **E-Mail**, über **ntfy** (Thema auf dem Server, den die Werkstatt unter Einstellungen → Meldungen einträgt) oder über **Apprise** (Telegram, Discord, Slack, Pushover, Pushbullet). Alles ist freiwillig. Wer keinen Weg hinterlegt hat, sieht auf jeder Seite einen Hinweis, dass er selbst im Auftrag nach dem Status schauen muss, und die Werkstatt sieht ihn in der Freundesliste als „keine Benachrichtigung“.
- **Meldungs-Stufen:** Jeder Freund wählt, wann er eine Meldung bekommt: bei jeder Statusänderung (Standard, wie bisher), nur wenn ein Auftrag fertig oder abgelehnt ist, oder keine Status-Meldungen. Nachrichten, Angebote und Zuteilungen der Werkstatt kommen immer an. Die Stufe und die Pause gelten für alle Wege.
- **Apprise mit Schutz:** Erlaubt sind nur Dienste mit festem Zielserver, Adressen mit „?“-Zusätzen werden abgelehnt, und die Adresse wird nach dem Speichern nie wieder angezeigt. Bei ntfy trägt der Freund nur sein Thema ein, der Server ist fest der der Werkstatt. So kann niemand die App auf Geräte im Heimnetz richten.
- **G-code am Auftrag hinterlegen:** Hochladen, herunterladen, ersetzen und entfernen; später lässt er sich ohne neue Datei an den Drucker senden. Die Farben (Werkzeuge) werden beim Hochladen einmal gelesen, damit die CFS-Zuordnung auch bei Mehrfarben-G-code stimmt.

### Geändert
- **Zuteilen** steht als eigene Zeile unter „Von“, mit Namenssuche.
- **Statistik:** Lange Farbnamen werden gekürzt und zeigen den vollen Namen als Tooltip.
- **Neue Abhängigkeit:** `apprise` (Version 2.3.0), geprüft mit `pip-audit`.

## [1.14.2] – 2026-12-07

Fasst alle Veröffentlichungen dieses Tages zusammen (1.14.0 bis 1.14.2).

### Neu
- **Eigene Aufträge ändern und löschen:** Solange ein Auftrag „neu“ ist, ändert der Freund Titel, Stückzahl und Filament oder löscht ihn samt Dateien. Die Werkstatt bekommt eine Meldung. Hat die Werkstatt schon einen Preis genannt, geht nur noch Löschen; bezahlte Aufträge lassen sich nicht löschen.
- **Creality K2 über Moonraker (optional):** Unter Einstellungen → Drucker trägst du die Adresse des Druckers ein (am K2 Port 4408). Die Warteschlange zeigt, ob er erreichbar ist und was gerade läuft. Bei einem angenommenen Auftrag schickst du das in Creality Print geslicte G-code an den Drucker und startest es. Der Auftragsstatus bleibt dabei auf „geplant“.
- **CFS-Fach beim Start:** Beim Senden wählst du das Fach (1A–1D) oder den Spulenhalter, bei mehreren Farben je Farbe ein Fach. Die Zuordnung gilt nur für diesen Druck und ist beim nächsten Senden vorausgewählt.
- **Bild und Zeitraffer vom Drucker:** Mit der JPEG-Adresse von go2rtc speichert die App ein Standbild, sobald der Drucker den gesendeten Job als fertig meldet, und holt den Zeitraffer als MP4. Beides sieht der Auftraggeber im Auftrag, das Standbild geht mit der Mail „Gedruckt“ mit. Solange genau diese Datei druckt, gibt es ein Livebild.
- **MakerWorld-Vorschau (Versuch, abschaltbar):** Unter Einstellungen → Verbindungen → Link-Vorschau holt die App Titel und Bild auf Wunsch über die Modell-Schnittstelle von MakerWorld, auch für schon eingereichte Aufträge ohne Bild. Standard ist aus. Die Nutzungsbedingungen von MakerWorld erlauben den automatischen Abruf nicht, die Entscheidung liegt bei dir.
- **Spoolman: eigene Sorten und Mehrfarben:** Sorten wie „PLA Basic“ oder „PETG Matte“ kommen mit Name und Dichte aus Spoolman, statt übersprungen zu werden. Mehrfarben-Filamente zeigen ihre erste Farbe.
- **Spoolman: Preis pro kg wählbar:** höchster Spulenpreis, Durchschnitt, niedrigster oder nicht übernehmen; sinkende Preise nur, wenn du es einschaltest.
- **Werkstatt-Auftrag einem Freund zuteilen:** Einen selbst angelegten Auftrag gibst du im Auftrag unter „Von“ einmalig einem aktiven Freund. Er sieht ihn danach unter seinen Aufträgen und bekommt eine Mail. Im Guthaben-Modus wird bei „geplant“ oder fertigen Aufträgen sofort abgebucht, wenn das Guthaben reicht; sonst bleibt der Auftrag offen.

### Geändert
- **Prüfung der Drucker-Adresse** ohne regulären Ausdruck (Hinweis aus dem Code-Scanning).
- **Spoolman merkt sich die Filament-ID:** Ein Umbenennen in Spoolman benennt die Farbe um, statt eine zweite anzulegen. Farben, deren Filament ganz aus Spoolman verschwindet, sehen Freunde nicht mehr. Von Hand angelegte Farben bleiben, wie sie sind.

### Behoben
- **Schräg liegende Modelle:** Die Maßprüfung hat die umschließende Box gedreht statt der Eckpunkte. Ein Teil, das im Slicer diagonal aufs Bett passt, galt dadurch als zu groß. Gemessen werden jetzt die Eckpunkte. Danke an elpatron68 für Fehlersuche und Lösung (#31)!

### Beitrag
- Creality K2 (#27) und MakerWorld-Vorschau (#28) stammen von elpatron68, die Idee zum Ändern und Löschen (#25) und der Plan zum Zuteilen (#26) ebenfalls, danke! Die Spoolman-Verbesserungen gehen auf den gründlichen Test von maume86 zurück (#29), danke!

## [1.13.0] – 2026-12-06

Fasst alle Veröffentlichungen dieses Tages zusammen (1.12.0 bis 1.13.0).

### Neu
- **Kostenschätzung im Auftrag:** Unter Einstellungen → Werkstatt wählst du zwischen reinen Materialkosten und Gesamtkosten mit Werkstattaufschlag. Gesamtkosten lassen sich einfach oder mit Filament, Strom, Arbeit und Wartung anhand der geschätzten Druckzeit berechnen; die Druckzeit lässt sich pro Auftrag überschreiben. Die Anzeige gilt in Liste, Auftrag und Status-Mails.
- **Schätzung als Preis übernehmen:** Im Auftrag übernimmt die Werkstatt die angezeigte Schätzung mit einem Klick als festen Preis (nur bei eingeschaltetem „Vorab zahlen“).
- **Spoolman: Zeitplan für den Abgleich:** Unter Einstellungen → Filamente lässt sich ein Intervall in Minuten einstellen (0 = aus), wie bei Bambuddy. Der Zeitplan gilt erst, nachdem einmal von Hand importiert wurde; bei einer neuen Adresse beginnt es von vorn.
- **Bambuddy-Synchronisierung:** Unter Einstellungen → Filamente sofort synchronisieren oder ein Intervall in Minuten einstellen (0 = aus). Je Sorte wird der höchste Kilopreis der Spulen (Standard) oder der Median übernommen. Manuelle Preise bleiben erhalten.
- **Umrechnung von Bambuddy-Preisen:** Bei unterschiedlichen Währungen rechnet die Synchronisierung importierte Preise automatisch mit Frankfurter-Referenzkursen um.
- **Bambuddy-Bestand:** Der Abgleich blendet importierte Farben ohne Vorrat aus, zeigt sie bei Nachschub wieder an und markiert niedrigen Bestand in den Einstellungen und im Auftragsformular anhand der Bambuddy-Grenzwerte. Gelöschte Farben und Sorten bleiben bis zum manuellen Hinzufügen ausgeschlossen. Sind die Bambuddy-Einstellungen nicht verfügbar, werden die Farben weiterhin abgeglichen.

### Geändert
- **Guthaben wird erst bei Annahme abgebucht:** Bei Guthaben-Modus bucht die App den Preis ab, wenn die Werkstatt den Auftrag auf „Geplant“ setzt, nicht schon beim Einreichen. So kann die Werkstatt vorher einen Preis festlegen oder ein Angebot machen.

### Sicherheit
- **CSRF-Schutz:** Jedes Formular der angemeldeten Nutzer trägt jetzt einen Token der Sitzung, auch das Hochladen der Vorschau. Fremde Seiten können in deinem Namen nichts mehr abschicken. Offene Seiten vor dem Update einmal neu laden.

### Beitrag
- Die Bambuddy-Synchronisierung stammt von bucketphobia (#23), die Kostenschätzung ebenfalls (#24), danke!

## [1.11.3] – 2026-12-05

Fasst alle Veröffentlichungen dieses Tages zusammen (1.10.0 bis 1.11.3).

### Neu
- **Mehrere 3D-Dateien pro Auftrag:** für Freunde beim Einreichen und für die Werkstatt im Auftrag (bis 20, je Upload zusammen bis 100 MB). Jede Datei wird gegen den Druckbereich geprüft, die Vorschau lässt sich umschalten, per Häkchen zählt eine Datei in den Preis, und „In Slicer öffnen“ fragt nach der Datei.
- **App auf den Startbildschirm:** Auf Handy und Tablet zeigt die App nach der Anmeldung, wie das geht; wo der Browser es anbietet, mit einem Knopf zum Installieren. Der Hinweis lässt sich wegklicken.
- **Systemsicherung in der Oberfläche:** Unter Einstellungen → Werkstatt lädst du Datenbank und Bilder herunter und spielst sie nach einer Neuinstallation per Upload wieder ein (Admin-Passwort nötig, Upload bis 100 MB). 3D-Dateien sind nicht enthalten.
- **3D-Dateien auf eigenem Laufwerk (optional):** `compose.models.yaml` mit `MODELS_PATH` in der `.env`.
- **Spoolman (optional, experimentell):** Sorten, Farben, Bestand und Preise per Knopf übernehmen. Aufgebrauchte Farben sehen Freunde nicht mehr; ein Preis wird nur ersetzt, wenn Spoolman teurer ist oder noch keiner eingetragen war.
- **Saudi-Riyal:** SAR steht unter Einstellungen → Werkstatt → Währung zur Auswahl. Beitrag von bucketphobia (#22), danke!

### Geändert
- Ein neuer Upload im Auftrag ersetzt die vorhandene Datei nicht mehr, sondern kommt dazu.
- Vor dem Update eine Sicherung anlegen (inklusive 3D-Dateien): Vorhandene Aufträge werden beim ersten Start in die neue Dateiliste übernommen.

### Berichtigt
- **Sicherheit – offene Weiterleitung nach der Anmeldung:** Ein präparierter Link konnte nach dem Login auf eine fremde Seite führen (Tabulatorzeichen im Parameter `next`). Bitte aktualisieren.
- Der Eintrag zu 1.9.0, MakerWorld werde nicht mehr abgerufen, traf auf die veröffentlichte Fassung nicht zu und ist entfernt. Die App versucht den Abruf weiterhin; MakerWorld blockt ihn, dann steht die Domain als Titel da. Titel und Bild kannst du selbst eintragen.

## [1.9.0] – 2026-12-04

### Neu
- **Filamente aus Bambuddy übernehmen (optional, experimentell):** Unter Einstellungen → Verbindungen trägst du Adresse und API-Schlüssel deines Bambuddy ein (Recht „Read Status“ genügt). Der Knopf „Aus Bambuddy übernehmen“ unter Filamente ergänzt fehlende Sorten und Farben; geändert oder gelöscht wird nichts. Noch nicht mit einem echten Bambuddy getestet, Rückmeldungen willkommen. Idee von bucketphobia (#21), danke!
- **Mehrere Anfragen gleichzeitig:** Eine langsame Link-Vorschau hält die anderen nicht mehr auf (gunicorn mit 8 Threads). Änderungen werden weiter nacheinander gespeichert, damit etwa eine Einladung nicht doppelt eingelöst wird. Wer gunicorn selbst startet: nur ein Worker-Prozess.
- **Handbuch** ([docs/HANDBUCH.md](docs/HANDBUCH.md), auch auf [Englisch](docs/MANUAL.md)): Installation, erste Schritte, Freunde einladen, Alltag in der Werkstatt, FAQ und Troubleshooting für häufige Fehler beim Installieren, jeweils mit Screenshots (Demodaten). Die Bilder in der README sind neu aufgenommen, die englische README zeigt sie mit englischer Oberfläche.

### Behoben
- `.env.example`: Die Zeilen `PUBLIC_URL` und `COMPOSE_FILE` für einen anderen Server standen aktiv in der Vorlage. Wer sie unverändert kopierte, bekam einen Compose-Fehler (fehlende `compose.server.yaml`) und falsche Einladungslinks. Beide Zeilen sind jetzt auskommentiert, `PUBLIC_URL` mit einer neutralen Beispieladresse.

## [1.8.0] – 2026-11-28

### Neu
- **Eigenes Aussehen:** Unter Einstellungen → Werkstatt → Aussehen gibst du deiner Werkstatt einen **eigenen Namen** (bis 40 Zeichen, erscheint in Kopfzeile, Browser-Tab und Anmeldeseite) und wählst eines von neun **Designs**, jedes mit eigenem Layout und hell wie dunkel: **Werkstatt** (Orange, wie bisher), **Wald** (Grün, Serifenüberschriften, weiche Rundungen), **Blueprint** (Blau, kantig, Seitenleiste), **Glas** (Milchglas-Leiste, Segment-Reiter), **Aurora** (Violett, getönte Flächen, Navigationsleiste, auf dem Handy unten), **Panel** (Seitenmenü mit Akzent-Balken), **Terminal** (Monospace, grün, eckig), **Zeitung** (Serifen, Titelkopf, Linien) und **Pop** (dicke Rahmen, harte Schatten). Reines CSS, keine neue Abhängigkeit.

- **Mails im Aussehen deiner Werkstatt:** Status-Mails, Mails zu Rückfragen und die Passwort-Mail tragen den **Werkstattnamen** im Kopf, in der Fußzeile („Du bekommst diese Mail, weil du in *Name* eine E-Mail-Adresse hinterlegt hast.“) und als **Absendername**. Dazu kommen Akzentfarbe, Schrift, Rundung und ein Logo in der Farbe des gewählten Designs. Die **Klartext-Fassung** jeder Mail enthält den Namen und die Fußzeile ebenfalls. Ohne eigenen Namen sehen die Mails aus wie bisher.

### Behoben
- **Auftragsseite bei wenig Platz:** Die rechte Spalte konnte bis an den Bildschirmrand wachsen, etwa neben einer Seitenleiste. Die Spalten halten jetzt ihren Platz.

## [1.7.2] – 2026-11-28

### Neu
- **Titel nachträglich ändern:** Im Auftrag gibt es die Karte „Titel ändern“ (Freunde bei ihren eigenen Aufträgen, die Werkstatt bei allen). Praktisch, wenn die Vorschau nicht klappt, etwa bei MakerWorld. Idee von maume86 (#17), danke!
- **Bild aus der Zwischenablage:** Ein kopiertes Bild lässt sich mit Strg+V direkt einfügen, beim neuen Auftrag und bei „Vorschaubild ersetzen“. Das Bild muss nicht erst als Datei gespeichert werden. Typ und Größe (bis 5 MB) prüft der Server wie bisher.
- **GitHub-Link im Fuß:** Die Werkstatt sieht unten einen kurzen Weg zum Projekt auf GitHub. Freunde sehen ihn nicht.

### Geändert
- „Titel ändern“ und „Vorschaubild ersetzen“ stehen jetzt gleich unter den Auftragsdaten, man muss nicht mehr scrollen.

## [1.7.1] – 2026-11-27

### Geändert
- **Einstellungen übersichtlicher:** Der volle Tab „Werkstatt“ ist in drei Tabs geteilt: „Werkstatt“ (Archiv, Währung, Limit, Vorab zahlen, Trinkgeld), „Benachrichtigungen“ (Mail, ntfy) und „Vorschau & Slicer“. Speichern führt in den jeweils richtigen Tab zurück.

## [1.7.0] – 2026-11-27

### Neu
- **Push-Nachrichten über ntfy:** Bei neuen Druckwünschen und Rückfragen bekommt die Werkstatt auf Wunsch eine Push-Nachricht aufs Handy, über ntfy.sh oder den eigenen ntfy-Server (auch im Heimnetz). Einrichten unter Einstellungen → Werkstatt → Push-Nachricht über ntfy: Adresse des Themas, optional Zugangstoken oder Benutzer:Passwort (verschlüsselt gespeichert, `NTFY_TOKEN` in der `.env` hat Vorrang), Knopf für eine Testnachricht, pausierbar. Funktioniert auch ohne Mailversand. Keine neue Abhängigkeit. Idee und Grundstock von GhostService (PR #18), danke!

## [1.6.2] – 2026-11-24

### Neu
- **Vorschau für Thingiverse und Cults3D:** Mit einem eigenen, kostenlosen Zugang (Thingiverse-App-Token, Cults3D-Nickname mit API-Schlüssel) holt die App Titel und Bild über deren offizielle Schnittstellen. Ohne Zugang bleibt alles wie bisher. Eine kurze Anleitung steht im README.
- **Zugänge in den Einstellungen:** Unter Einstellungen → Werkstatt → Link-Vorschau trägst du die Zugänge direkt in der Weboberfläche ein, ohne Docker-Kenntnisse. Sie werden **verschlüsselt** gespeichert (abgeleitet aus `SECRET_KEY`) und nie wieder angezeigt. Variablen in der `.env` (`THINGIVERSE_TOKEN`, `CULTS3D_USER`, `CULTS3D_KEY`) haben weiter Vorrang. Neue Abhängigkeit: `cryptography`.

## [1.6.1] – 2026-11-24

### Behoben
- **Vorschau bei Printables-Links:** Printables sperrt den Abruf der Webseite. Titel und Bild kommen jetzt über dessen Schnittstelle, die Vorschau funktioniert wieder.
- **MakerWorld:** Die Seite sperrt den automatischen Abruf weiterhin. Beim Einreichen lässt sich jetzt **ein eigenes Bild** hochladen (aufklappbar unter dem Link), der Titel kommt aus dem Titelfeld. Der automatische Abruf folgt, sobald er möglich ist.

### Geändert
- **Bilder klein als WebP:** Vorschaubilder werden auf höchstens 800 Pixel verkleinert und als WebP gespeichert (statt Originale von mehreren MB). Neue Abhängigkeit: Pillow.
- Der Abruf meldet sich mit einem eigenen, ehrlichen Namen (`PleasePrintit-LinkPreview`).
- Aufräumarbeiten im Code (Zahlen-Eingaben, Geld-Anzeige).

## [1.6.0] – 2026-11-22

### Neu
- **Währung einstellbar:** In Einstellungen → Werkstatt wählst du die Währung (EUR, USD, GBP, CHF, CAD, AUD, SEK, NOK, DKK, PLN, CZK). Euro zeigt weiter „€“, alle anderen ihr Kürzel, z. B. „12,50 USD“. Es wird nichts umgerechnet.
- **Status-Bereich aufgeräumt:** Die Werkstatt sieht nur noch den **nächsten Schritt** (Annehmen → Gedruckt → Unterwegs → Zugestellt). Das Feld für die Sendungsnummer erscheint nur, wenn es gebraucht wird. „Ablehnen“ ist aufklappbar. Die freie Auswahl aller Status gibt es weiter als „Status frei ändern (Korrektur)“.

Danke an @dexxfm für beide Ideen.

## [1.5.1] – 2026-11-22

### Behoben
- **Klare Fehlermeldungen:** Fehler erscheinen jetzt als normale Seite der App mit verständlichem Text und einem Knopf zurück zur Übersicht, nicht mehr als rohes „Bad Request“. Neu verständlich sind unter anderem ungültige Zahlen bei Preis, Guthaben und Aufschlag sowie eine abgelaufene Sitzung.
- **Preis aushandeln:** Hat der Freund ein Angebot nicht beantwortet (oder gar keine Mail), kommt die Werkstatt jetzt weiter: Mit **„Als abgemacht eintragen“** hält sie eine mündliche Einigung fest. Vorher blieb der Auftrag bei „Der Preis ist noch nicht abgemacht“ hängen.

## [1.5.0] – 2026-11-22

### Neu
- **Versand:** Nach „Gedruckt“ gibt es die Schritte **Unterwegs** und **Zugestellt**, mit Status-Mail an den Freund. Beim Setzen auf „Unterwegs“ trägst du eine **Sendungsnummer oder einen Verfolgungs-Link** ein. Sie steht in der Mail und im Auftrag, ein Link wird klickbar. Wer abholt, sieht weiter nur die bisherigen Schritte.
- **Preis aushandeln:** Die Werkstatt schickt ein Angebot, der Freund nimmt an oder macht einen Gegenvorschlag, die Werkstatt nimmt ihn an oder schickt ein neues Angebot. Bis der Preis abgemacht ist, wird nicht geplant, gedruckt oder abgebucht. Beide Seiten bekommen eine Mail.
- **Limit offener Aufträge einstellbar:** In Einstellungen → Werkstatt legst du fest, wie viele Aufträge ein Freund gleichzeitig offen haben darf. Der Standard ist jetzt **50** statt 10.
- **Status-Mails im neuen Design:** Die Ablauf-Leiste in den Mails zeigt Sechsecke mit dem Filament-Faden wie in der App, auch mit den Versand-Schritten.

Danke an @dexxfm für die Ideen zu Versand und Preisabsprache.

## [1.4.0] – 2026-11-21

### Neu
- **Vorab zahlen (optional):** In Einstellungen → Werkstatt wählst du den Modus: aus, **Haken pro Auftrag** oder **Guthaben-Konto**. Eingeschaltet wird es pro Freund auf der Freunde-Seite. Der Preis ist Filamentkosten plus ein Aufschlag in Prozent (Startwert 30 %) für Strom, Verschleiß und Ausschuss; ohne Volumen oder Preis pro kg legst du ihn am Auftrag selbst fest.
  - Ohne Zahlung lässt sich ein Auftrag nicht auf „Geplant“ setzen.
  - Beim Guthaben bucht die App beim Einreichen ab, sobald es reicht, und bucht abgelehnte Aufträge zurück. Freunde sehen Kontostand und Verlauf im Profil.
  - Das Geld läuft außerhalb der App (bar, PayPal), sie rechnet und merkt sich nur den Stand.
- **Neue Ablauf-Leiste:** Sechsecke mit einem Filament-Faden, der von Schritt zu Schritt dicker wird. Die Schritte erscheinen nacheinander mit Animation.
- **Animierte Icons:** Alle Icons bewegen sich beim Überfahren von Knöpfen, Links und Tabs. Mit „Bewegung reduzieren“ im System bleibt alles ruhig.

### Sicherheit
- Bei STEP-Dateien kommt das Volumen vom Browser des Freundes. Der Preis wird daraus nie berechnet, die Werkstatt legt ihn fest.

## [1.3.0] – 2026-11-17

### Neu
- **Mail an die Werkstatt bei neuem Druckwunsch:** Adresse in Einstellungen → Werkstatt eintragen. Leer = keine Mails.
- **Rückfragen am Auftrag:** Freund und Werkstatt schreiben sich direkt am Auftrag, die jeweils andere Seite bekommt eine Mail. Schluss mit „Welche Größe?“ im Chat.
- **Interne Notiz:** ein Textfeld am Auftrag, das nur die Werkstatt sieht, z. B. für Druckeinstellungen.
- **Platz in der Warteschlange:** Freunde sehen „Platz 3 in der Warteschlange“. Geplantes zählt vor Neuem.
- **Nochmal drucken:** Gedruckte Aufträge lassen sich mit einem Klick erneut bestellen. Datei, Bild und Filament werden übernommen.
- **Foto vom fertigen Druck:** Die Werkstatt lädt ein Foto hoch. Der Freund sieht es im Auftrag und bekommt es als Anhang der Mail „Gedruckt“.
- **Mails pausieren:** Freunde (Profil) und Werkstatt (Einstellungen) können Mails abschalten, ohne die Adresse zu löschen.

### Behoben
- gunicorn 27 meldete beim Start `Control server error: Read-only file system`. Die nicht benötigte Steuer-Schnittstelle ist jetzt abgeschaltet (`--no-control-socket`).

### Sicherheit
- gunicorn 26.2.0 → 27.0.0 (strengere Prüfung von HTTP-Anfragen).

## [1.2.0] – 2026-11-09

### Neu
- **„In Slicer öffnen“:** Knöpfe im Auftrag öffnen die 3D-Datei direkt in OrcaSlicer, Bambu Studio oder Creality Print am PC. Welche Knöpfe erscheinen, wählst du in Einstellungen → Werkstatt. Der Slicer holt die Datei über einen signierten Link, der eine Stunde gilt.

## [1.1.0] – 2026-11-07

### Neu
- **Archiv mit Suche:** Gedruckte und abgelehnte Aufträge wandern nach einer einstellbaren Frist (Standard 14 Tage, 0 = nur per Knopf) oder per Knopf ins Archiv, auch mehrere auf einmal. Suche nach Titel, Datei, Freund und Zeitraum. Freunde merken davon nichts.
- **Statistik:** Aufträge, Gramm und Materialkosten pro Monat, beliebte Filamente und Farben, Wartezeit und Ablehnungsgründe für die Werkstatt. Jeder Freund sieht seine eigenen Zahlen im Profil.
- **Trinkgeld-Knopf:** Eigener Link (PayPal.me, Ko-fi …) erscheint bei gedruckten Aufträgen. Die App selbst verarbeitet kein Geld.
- **STEP-Dateien** aus CAD-Programmen mit 3D-Vorschau, Maßen und Volumen, direkt im Browser gelesen.

### Geändert
- Einstellungen in vier Tabs: Drucker, Filamente, Werkstatt, Rechtliches.
- Neue Filamente aus einer festen Sortenliste (14 Sorten) mit vorausgefüllter Dichte statt Freitext.

### Behoben
- Abgelehnte Aufträge mit Begründung ließen sich in der Werkstatt nicht öffnen (Fehler 500).

### Sicherheit
- Der STEP-Leser (occt-import-js 0.0.23, LGPL-2.1) läuft abgeschottet in einem Web Worker. Nur dort ist `eval` erlaubt, alle Seiten bleiben ohne.

## [1.0.0] – 2026-11-07

Erste Version zum Selbsthosten.

### Funktionen
- **Aufträge per Link oder Datei:** Link zu Printables, MakerWorld oder Thingiverse (Titel und Vorschaubild werden geholt) oder eigene STL- bzw. 3MF-Datei.
- **3D-Vorschau im Browser** mit Maßen und Prüfung, ob das Modell aufs Druckbett passt.
- **Filamente und Farben** aus deinem Bestand, auf Wunsch „Zufällig“. Mit Preis pro kg gibt es eine Schätzung der Materialkosten.
- **„Für dich gedruckt“:** Teile, Gewicht und Materialkosten pro Freund im Profil und in der Freundesliste.
- **Klarer Status:** eingereicht → geplant → gedruckt, oder abgelehnt mit Grund. Optional Benachrichtigung per E-Mail.
- **Nur auf Einladung:** Einladungslinks gelten 7 Tage und einmal. Konten lassen sich sperren, „Passwort vergessen“ per E-Mail.
- **Faire Grenzen:** höchstens 10 offene Aufträge und 500 MB 3D-Dateien pro Person.
- **Deutsch, Englisch, Französisch** für die ganze App, Mails immer in der Sprache des Empfängers.
- **Handyfreundlich:** auf dem Startbildschirm installierbar (PWA), helles und dunkles Design.
- **Impressum und Datenschutz** eingebaut, für Adress-Sammler unlesbar.
- **Läuft fast überall:** fertiges Image für x86 und ARM64 (auch Raspberry Pi 4/5), SQLite statt Datenbankserver, ca. 50 MB RAM.
- **Tägliche Sicherung** mit Prüfwerkzeug, die letzten 14 bleiben erhalten.
- **Sicher von Haus aus:** SSRF-Schutz beim Laden von Vorschauen, CSP- und HSTS-Header, Bremse gegen Passwort-Raten, Container ohne Zusatzrechte mit schreibgeschütztem Dateisystem.

### Rund ums Projekt
- Installation mit Docker Compose oder Dockhand, Anleitung auf Deutsch und Englisch.
- Tests, Compose-Prüfung und Docker-Probestart per GitHub Actions, Dependabot für Abhängigkeiten.
- MIT-Lizenz, `SECURITY.md`, Issue-Vorlagen und `AGENTS.md`.

[Unreleased]: https://github.com/neodk2004/pleaseprintit/compare/v1.23.0...HEAD
[1.23.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.22.0...v1.23.0
[1.22.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.21.1...v1.22.0
[1.21.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.19.1...v1.21.1
[1.19.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.19.0...v1.19.1
[1.19.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.18.2...v1.19.0
[1.18.2]: https://github.com/neodk2004/pleaseprintit/compare/v1.18.1...v1.18.2
[1.18.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.17.2...v1.18.1
[1.17.2]: https://github.com/neodk2004/pleaseprintit/compare/v1.16.0...v1.17.2
[1.16.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.15.0...v1.16.0
[1.15.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.14.2...v1.15.0
[1.14.2]: https://github.com/neodk2004/pleaseprintit/compare/v1.13.0...v1.14.2
[1.13.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.11.3...v1.13.0
[1.11.3]: https://github.com/neodk2004/pleaseprintit/compare/v1.9.0...v1.11.3
[1.9.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.8.0...v1.9.0
[1.8.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.7.2...v1.8.0
[1.7.2]: https://github.com/neodk2004/pleaseprintit/compare/v1.7.1...v1.7.2
[1.7.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.6.2...v1.7.0
[1.6.2]: https://github.com/neodk2004/pleaseprintit/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/neodk2004/pleaseprintit/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/neodk2004/pleaseprintit/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/neodk2004/pleaseprintit/releases/tag/v1.0.0
