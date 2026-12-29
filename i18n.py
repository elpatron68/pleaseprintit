"""Übersetzungen ohne Zusatzpaket: Schlüssel ist der deutsche Text, dazu (Englisch, Französisch).
Fehlt ein Eintrag, erscheint der deutsche Text. test_i18n.py prüft, dass jeder _()/t()-Text hier steht.
Neue Sprache: Kürzel in LANGS ergänzen und jedem Eintrag eine weitere Spalte geben."""

LANGS = {"de": "Deutsch", "en": "English", "fr": "Français"}
DEFAULT = "de"

T = {
    "Deine Meldungen (Auftragsnummer, Titel, Nachrichten der Werkstatt, Link) laufen dann über diesen ntfy-Server. Dessen Datenschutzregeln gelten zusätzlich.": (
        "Your notifications (request number, title, messages from the workshop, link) then go through this ntfy server. Its privacy rules apply as well.",
        "Tes notifications (numéro de la demande, titre, messages de l’atelier, lien) passent alors par ce serveur ntfy. Ses règles de confidentialité s’appliquent aussi."),
    "Deine Meldungen (Auftragsnummer, Titel, Nachrichten der Werkstatt, Link) gehen dann an den Dienst hinter dieser Adresse, z. B. Telegram. Dessen Datenschutzregeln gelten zusätzlich.": (
        "Your notifications (request number, title, messages from the workshop, link) then go to the service behind this address, e.g. Telegram. Its privacy rules apply as well.",
        "Tes notifications (numéro de la demande, titre, messages de l’atelier, lien) sont alors envoyées au service derrière cette adresse, p. ex. Telegram. Ses règles de confidentialité s’appliquent aussi."),
    "Sobald hier ein Server steht, hängt die Datenschutzseite automatisch einen Absatz dazu an.": (
        "As soon as a server is entered here, the privacy page automatically appends a paragraph about it.",
        "Dès qu’un serveur est saisi ici, la page de confidentialité ajoute automatiquement un paragraphe à ce sujet."),
    "Nutzt jemand ntfy, Apprise oder Push, hängt die Seite dafür automatisch einen Absatz an deinen Text an (siehe Vorschau). Er steht nicht in diesem Feld.": (
        "If anyone uses ntfy, Apprise or push, the page automatically appends a paragraph about it to your text (see preview). It is not part of this field.",
        "Si quelqu’un utilise ntfy, Apprise ou le push, la page ajoute automatiquement un paragraphe à ton texte (voir l’aperçu). Il ne fait pas partie de ce champ."),
    "Wartung": ("Maintenance", "Entretien"),
    "Werkstatt -- Drucker": ("Workshop -- printers", "Atelier -- imprimantes"),
    "Wartung fällig": ("Maintenance due", "Entretien à faire"),
    "Das Intervall muss zwischen 1 und {n} Tagen liegen.": ("The interval must be between 1 and {n} days.", "L’intervalle doit être compris entre 1 et {n} jours."),
    "Das Datum ist ungültig oder liegt in der Zukunft.": ("The date is invalid or in the future.", "La date est invalide ou dans le futur."),
    "Bitte Drucker und Aufgabe angeben.": ("Please enter a printer and a task.", "Indique une imprimante et une tâche."),
    "in {n} Tagen": ("in {n} days", "dans {n} jours"),
    "alle {n} Tage": ("every {n} days", "tous les {n} jours"),
    "zuletzt {date}": ("last {date}", "dernier le {date}"),
    "Erledigt": ("Done", "Fait"),
    "Notiz (freiwillig)": ("Note (optional)", "Note (facultative)"),
    "Ändern": ("Edit", "Modifier"),
    "Intervall in Tagen": ("Interval in days", "Intervalle en jours"),
    "Zuletzt gemacht am": ("Last done on", "Fait la dernière fois le"),
    "Neue Aufgabe": ("New task", "Nouvelle tâche"),
    "Aufgabe": ("Task", "Tâche"),
    "z. B. Druckbett reinigen": ("e.g. clean the print bed", "p. ex. nettoyer le plateau"),
    "Anlegen": ("Create", "Créer"),
    "Vorlage anlegen": ("Add template", "Ajouter le modèle"),
    "Verlauf": ("History", "Historique"),
    "Noch keine Aufgaben. Leg unten eine an oder nimm die Vorlage.": ("No tasks yet. Add one below or use the template.", "Aucune tâche pour l’instant. Ajoutes-en une ci-dessous ou prends le modèle."),
    "X-Achse reinigen und schmieren": ("Clean and lubricate the X axis", "Nettoyer et lubrifier l’axe X"),
    "Y-Achse reinigen und schmieren": ("Clean and lubricate the Y axis", "Nettoyer et lubrifier l’axe Y"),
    "Z-Spindeln reinigen und schmieren": ("Clean and lubricate the Z lead screws", "Nettoyer et lubrifier les vis mères Z"),
    "Riemenspannung prüfen": ("Check belt tension", "Vérifier la tension des courroies"),
    "Düse prüfen": ("Check the nozzle", "Vérifier la buse"),
    "Extruderzahnrad reinigen": ("Clean the extruder gear", "Nettoyer l’engrenage de l’extrudeur"),
    "Lüfter reinigen": ("Clean the fans", "Nettoyer les ventilateurs"),
    "Filter wechseln": ("Replace the filter", "Changer le filtre"),
    "Druckbett reinigen": ("Clean the print bed", "Nettoyer le plateau"),
    "Bitte ein Druckermodell wählen.": ("Please choose a printer model.", "Choisis un modèle d’imprimante."),
    "Vorlage für ein Druckermodell": ("Template for a printer model", "Modèle pour une imprimante"),
    "Legt die üblichen Aufgaben für das Modell an, Start heute. Die Tage sind Richtwerte: Prüf sie mit der Anleitung deines Druckers und ändere sie bei Bedarf.": ("Creates the usual tasks for the model, starting today. The days are guidelines: check them against your printer's manual and change them if needed.", "Crée les tâches habituelles pour le modèle, à partir d’aujourd’hui. Les jours sont indicatifs : vérifie-les avec le manuel de ton imprimante et ajuste-les si besoin."),
    "Druckermodell": ("Printer model", "Modèle d’imprimante"),
    "Eigener Name (freiwillig)": ("Your own name (optional)", "Nom personnel (facultatif)"),
    "Erinnerung für diese Aufgabe aus- oder einschalten": ("Turn the reminder for this task off or on", "Activer ou désactiver le rappel de cette tâche"),
    "Überfällig": ("Overdue", "En retard"),
    "Steht an": ("Coming up", "Bientôt"),
    "Alle Aufgaben von {printer} löschen": ("Delete all tasks of {printer}", "Supprimer toutes les tâches de {printer}"),
    "Betroffene Aufgaben: {n}. Der Verlauf bleibt erhalten.": ("Tasks affected: {n}. The history is kept.", "Tâches concernées : {n}. L’historique est conservé."),
    "Halten zum Löschen": ("Hold to delete", "Maintenir pour supprimer"),
    "ohne Erinnerung": ("no reminder", "sans rappel"),
    "Nicht erinnern": ("Don't remind", "Ne pas rappeler"),
    "Wieder erinnern": ("Remind again", "Rappeler à nouveau"),
    "{n} Tage drüber": ("{n} days over", "{n} jours de retard"),
    "1 Tag drüber": ("1 day over", "1 jour de retard"),
    "heute": ("today", "aujourd’hui"),
    "morgen": ("tomorrow", "demain"),
    "Mehr zu {task}": ("More on {task}", "Plus sur {task}"),
    "Mit Notiz erledigt": ("Done with note", "Fait avec note"),
    "Wird automatisch angehängt": ("Appended automatically", "Ajouté automatiquement"),
    "Im Moment nutzt niemand ntfy, Apprise oder Push, also hängt die Seite nichts an.": ("Nobody is using ntfy, Apprise or push at the moment, so nothing is appended.", "Personne n’utilise ntfy, Apprise ou le push pour l’instant, rien n’est ajouté."),
    # --- Allgemein, Navigation ---
    "In der Demo gesperrt.": ("Disabled in the demo.", "Désactivé dans la démo."),
    "In der Demo bitte eine 3D-Datei hochladen, Links sind gesperrt.": ("In the demo, please upload a 3D file; links are disabled.", "Dans la démo, envoie un fichier 3D ; les liens sont désactivés."),
    "Demo: Hier kannst du alles ausprobieren. Die Daten werden regelmäßig zurückgesetzt, bitte trage nichts Echtes ein.": ("Demo: try everything here. The data is reset regularly, so please do not enter anything real.", "Démo : essaie tout ici. Les données sont réinitialisées régulièrement, n'entre rien de réel."),
    "Demo-Zugänge: Werkstatt admin / demo1234, Freundin clara / demo1234.": ("Demo logins: workshop admin / demo1234, friend clara / demo1234.", "Accès démo : atelier admin / demo1234, amie clara / demo1234."),
    "Du bekommst keine Meldungen zu deinen Aufträgen.": ("You are not getting any notifications about your requests.", "Tu ne reçois aucune notification sur tes demandes."),
    "Benachrichtigung einrichten": ("Set up notifications", "Configurer les notifications"),
    "Benachrichtigungen": ("Notifications", "Notifications"),
    "Hinterlege mindestens einen Weg, damit wir dir sagen können, wie es um deine Aufträge steht: E-Mail, ntfy, Apprise oder Push im Browser. Alles ist freiwillig; ohne Weg schaust du selbst im Auftrag nach dem Status.":
        ("Add at least one way for us to tell you how your orders are doing: email, ntfy, Apprise or push. All of it is optional; without one you check the order for its status yourself.",
         "Indique au moins un moyen de te tenir au courant de tes commandes : e-mail, ntfy, Apprise ou le push. Tout est facultatif ; sans moyen, tu consultes toi-même l’état de la commande."),
    "ntfy-Thema": ("ntfy topic", "Sujet ntfy"),
    "z. B. druck-von-anna-7f3k": ("e.g. print-for-anna-7f3k", "p. ex. impression-anna-7f3k"),
    "Abonniere dasselbe Thema in der ntfy-App auf {server}. Wähl einen Namen, den niemand errät, er dient als Passwort.":
        ("Subscribe to the same topic in the ntfy app on {server}. Pick a name nobody can guess; it works like a password.",
         "Abonne-toi au même sujet dans l’appli ntfy sur {server}. Choisis un nom que personne ne devine : il sert de mot de passe."),
    "Apprise-Adresse": ("Apprise address", "Adresse Apprise"),
    "Telegram (tgram://), Discord (discord://), Slack (slack://), Pushover (pover://) oder Pushbullet (pbul://). Die Adresse wird nie wieder angezeigt; leer lassen = unverändert.":
        ("Telegram (tgram://), Discord (discord://), Slack (slack://), Pushover (pover://) or Pushbullet (pbul://). The address is never shown again; leave empty = unchanged.",
         "Telegram (tgram://), Discord (discord://), Slack (slack://), Pushover (pover://) ou Pushbullet (pbul://). L’adresse n’est plus jamais affichée ; vide = inchangée."),
    "Wann soll ich eine Meldung bekommen?": ("When should I get a notification?", "Quand dois-je recevoir une notification ?"),
    "Keine Status-Meldungen": ("No status notifications", "Pas de notifications d’état"),
    "Meldungen pausieren (Zugänge bleiben gespeichert)": ("Pause notifications (access stays saved)", "Mettre les notifications en pause (les accès restent enregistrés)"),
    "Testnachricht schicken": ("Send test message", "Envoyer un message de test"),
    "Klappt! So melden wir uns bei dir.": ("Works! This is how we will reach you.", "Ça marche ! C’est ainsi que nous te joindrons."),
    "Testnachricht ist raus.": ("Test message sent.", "Message de test envoyé."),
    "Versand fehlgeschlagen. Prüfe deine Angaben.": ("Sending failed. Check your details.", "Échec de l’envoi. Vérifie tes informations."),
    "Ein ntfy-Thema darf nur Buchstaben, Ziffern, - und _ enthalten.": ("An ntfy topic may only contain letters, digits, - and _.", "Un sujet ntfy ne peut contenir que des lettres, des chiffres, - et _."),
    "Diese Apprise-Adresse wird nicht unterstützt. Erlaubt sind Telegram, Discord, Slack, Pushover und Pushbullet, ohne „?“-Zusätze.":
        ("This Apprise address is not supported. Allowed are Telegram, Discord, Slack, Pushover and Pushbullet, without “?” options.",
         "Cette adresse Apprise n’est pas prise en charge. Telegram, Discord, Slack, Pushover et Pushbullet sont autorisés, sans options « ? »."),
    "Das sieht nicht wie die Adresse eines ntfy-Servers aus, z. B. https://ntfy.sh.": ("That does not look like the address of an ntfy server, e.g. https://ntfy.sh.", "Cela ne ressemble pas à l’adresse d’un serveur ntfy, p. ex. https://ntfy.sh."),
    "ntfy-Server für deine Freunde (optional)": ("ntfy server for your friends (optional)", "Serveur ntfy pour tes amis (facultatif)"),
    "Wenn du hier einen Server einträgst, können Freunde in ihrem Profil ein eigenes Thema angeben und bekommen darüber Meldungen zu ihren Aufträgen. Ist es dein eigener Server mit Zugang, gilt dein Zugang auch für sie. Leer = Freunde können ntfy nicht nutzen.":
        ("If you enter a server here, friends can set their own topic in their profile and get notifications about their orders. If it is your own server with access control, your access applies to them too. Empty = friends cannot use ntfy.",
         "Si tu indiques un serveur ici, tes amis peuvent définir leur propre sujet dans leur profil et recevoir des notifications sur leurs commandes. S’il s’agit de ton serveur avec accès protégé, ton accès s’applique aussi à eux. Vide = les amis ne peuvent pas utiliser ntfy."),
    "Bei jeder Statusänderung": ("On every status change", "À chaque changement d’état"),
    "Nur wenn ein Auftrag fertig oder abgelehnt ist": ("Only when an order is finished or rejected", "Seulement quand une commande est terminée ou refusée"),
    "Nachrichten, Angebote und Zuteilungen der Werkstatt bekommst du immer.": ("You always get messages, offers and assignments from the workshop.", "Tu reçois toujours les messages, offres et attributions de l’atelier."),
    "keine Benachrichtigung": ("not notified", "pas de notification"),
    "Zum Inhalt": ("Skip to content", "Aller au contenu"),
    "PleasePrintit – Startseite": ("PleasePrintit – home", "PleasePrintit – accueil"),
    "Hauptmenü": ("Main menu", "Menu principal"),
    "Werkstatt": ("Workshop", "Atelier"),
    "Aufträge": ("Requests", "Demandes"),
    "Freunde": ("Friends", "Amis"),
    "Einstellungen": ("Settings", "Réglages"),
    "Profil": ("Profile", "Profil"),
    "Hell/Dunkel umschalten": ("Toggle light/dark", "Basculer clair/sombre"),
    "Abmelden": ("Sign out", "Se déconnecter"),
    "Privat, nur für Freunde": ("Private, friends only", "Privé, réservé aux amis"),
    "Impressum": ("Legal notice", "Mentions légales"),
    "Datenschutz": ("Privacy", "Confidentialité"),
    "Sprache": ("Language", "Langue"),
    "Vorschau": ("Preview", "Aperçu"),
    "Ein 3D-Drucker druckt ein Herz": ("A 3D printer printing a heart", "Une imprimante 3D imprime un cœur"),
    "Traurig": ("Sad", "Triste"),
    "Ablauf": ("Progress", "Étapes"),
    "Zurück": ("Back", "Retour"),
    "Rechtliches": ("Legal", "Informations légales"),
    "Speichern": ("Save", "Enregistrer"),
    # --- Mail an die Werkstatt bei neuem Auftrag ---
    "Benachrichtigung": ("Notification", "Notification"),
    "Deine Adresse für eine Mail, sobald ein Freund einen Druckwunsch einreicht oder eine Rückfrage schreibt. Leer = keine Mails.":
        ("Your address for an e-mail whenever a friend submits a print request or asks a question. Empty = no e-mails.",
         "Ton adresse pour recevoir un e-mail dès qu'un ami envoie une demande d'impression ou pose une question. Vide = pas d'e-mails."),
    "Mails pausieren (Adresse bleibt gespeichert)": ("Pause e-mails (address stays saved)",
                                                     "Mettre les e-mails en pause (l'adresse reste enregistrée)"),
    "Dafür muss der Mailversand in der .env eingerichtet sein.":
        ("This requires e-mail sending to be set up in the .env file.",
         "Pour cela, l'envoi d'e-mails doit être configuré dans le fichier .env."),
    # --- Systemsicherung ---
    "Sicherung des Systems":
        ("System backup", "Sauvegarde du système"),
    "Konten, Aufträge, Einstellungen, Guthaben und Bilder. 3D-Dateien sind nicht enthalten. Die Datei enthält E-Mail-Adressen und Passwort-Hashes, bewahre sie sicher auf.":
        ("Accounts, requests, settings, credit and images. 3D files are not included. The file contains email addresses and password hashes, keep it safe.", "Comptes, demandes, réglages, crédit et images. Les fichiers 3D ne sont pas inclus. Le fichier contient des adresses e-mail et des empreintes de mots de passe, conserve-le en lieu sûr."),
    "Wiederhergestellt. Gespeicherte Zugänge (API-Schlüssel) musst du neu eingeben, falls sich der SECRET_KEY geändert hat.":
        ("Restored. If SECRET_KEY has changed, enter stored credentials (API keys) again.", "Restauration terminée. Si le SECRET_KEY a changé, saisis à nouveau les accès enregistrés (clés API)."),
    "Admin-Passwort":
        ("Admin password", "Mot de passe admin"),
    "Sicherung herunterladen":
        ("Download backup", "Télécharger la sauvegarde"),
    "Wiederherstellen":
        ("Restore", "Restaurer"),
    "Ersetzt alle Konten, Aufträge und Einstellungen durch den Stand der Sicherung. Der bisherige Stand wird vorher als vor-wiederherstellung-….tar.gz im Datenordner abgelegt.":
        ("Replaces all accounts, requests and settings with the state of the backup. The current state is saved first as vor-wiederherstellung-….tar.gz in the data folder.", "Remplace tous les comptes, demandes et réglages par l’état de la sauvegarde. L’état actuel est d’abord enregistré sous vor-wiederherstellung-….tar.gz dans le dossier de données."),
    "Sicherungsdatei (.tar.gz, bis 100 MB)":
        ("Backup file (.tar.gz, up to 100 MB)", "Fichier de sauvegarde (.tar.gz, 100 Mo maximum)"),
    "Das Passwort stimmt nicht.":
        ("Wrong password.", "Mot de passe incorrect."),
    "Das ist keine gültige PleasePrintit-Sicherung. Es wurde nichts geändert.":
        ("This is not a valid PleasePrintit backup. Nothing was changed.", "Ce n’est pas une sauvegarde PleasePrintit valide. Rien n’a été modifié."),
    # --- Spoolman ---
    "Spoolman (optional)":
        ("Spoolman (optional)", "Spoolman (facultatif)"),
    "Sorten, Farben, Bestand und Preise aus deinem Spoolman übernehmen. Der Knopf dafür steht unter „Filamente“.":
        ("Import materials, colours, stock and prices from your Spoolman. The button is under “Filaments”.", "Importe les matériaux, les couleurs, le stock et les prix depuis ton Spoolman. Le bouton se trouve sous « Filaments »."),
    "Adresse von Spoolman":
        ("Spoolman address", "Adresse de Spoolman"),
    "Abruf von Spoolman fehlgeschlagen:":
        ("Could not read from Spoolman:", "Impossible de lire Spoolman :"),
    "Aus Spoolman: {n} neue Farben, {p} Preise geändert, {e} Farben leer.":
        ("From Spoolman: {n} new colours, {p} prices changed, {e} colours empty.", "Depuis Spoolman : {n} nouvelles couleurs, {p} prix modifiés, {e} couleurs vides."),
    "Keine Preise übernommen: Spoolman rechnet in {c}.":
        ("No prices imported: Spoolman uses {c}.", "Aucun prix importé : Spoolman utilise {c}."),
    "Aus Spoolman übernehmen":
        ("Import from Spoolman", "Importer depuis Spoolman"),
    "leer, für Freunde ausgeblendet":
        ("empty, hidden from friends", "vide, masquée pour les amis"),
    "Deine Gruppen erlauben keine Anmeldung mit {name}.":
        ("Your groups do not allow sign-in with {name}.", "Tes groupes ne permettent pas la connexion avec {name}."),
    "Zu diesem {name}-Konto gibt es hier noch kein Konto. Du brauchst eine Einladung.":
        ("There is no account here for this {name} identity yet. You need an invitation.",
         "Il n’existe pas encore de compte pour cette identité {name}. Tu as besoin d’une invitation."),
    # --- SSO ---
    "Die Anmeldung per {name} klappt gerade nicht.": ("Signing in with {name} is not working right now.", "La connexion avec {name} ne fonctionne pas pour le moment."),
    "Dieses {name}-Konto ist schon mit einem anderen Konto verknüpft.": ("This {name} account is already linked to another account.", "Ce compte {name} est déjà associé à un autre compte."),
    "Dieses Konto ist gesperrt.": ("This account is disabled.", "Ce compte est bloqué."),
    "Zu diesem {name}-Konto gibt es hier noch kein Konto. Du brauchst eine Einladung, oder du meldest dich mit Passwort an und verknüpfst es im Profil.":
        ("There is no account here for this {name} account yet. You need an invite, or sign in with your password and link it in your profile.",
         "Il n'y a pas encore de compte ici pour ce compte {name}. Il te faut une invitation, ou connecte-toi avec ton mot de passe et associe-le dans ton profil."),
    "Mit {name} anmelden": ("Sign in with {name}", "Se connecter avec {name}"),
    "Konto mit {name} anlegen": ("Create account with {name}", "Créer le compte avec {name}"),
    "Anmeldung mit {name}": ("Sign-in with {name}", "Connexion avec {name}"),
    "✓ Verknüpft. Du kannst dich auch mit {name} anmelden.": ("✓ Linked. You can also sign in with {name}.", "✓ Associé. Tu peux aussi te connecter avec {name}."),
    "Verknüpfe dein Konto, dann kannst du dich auch mit {name} anmelden.": ("Link your account to also sign in with {name}.", "Associe ton compte pour te connecter aussi avec {name}."),
    "Mit {name} verknüpfen": ("Link with {name}", "Associer à {name}"),
    "Verknüpfung lösen": ("Unlink", "Dissocier"),
    "Ohne Verknüpfung brauchst du dein Passwort. Hast du keines, hilft dir „Passwort vergessen“ oder die Werkstatt.":
        ("Without the link you need your password. If you don't have one, use “Forgot password” or ask the workshop.",
         "Sans l'association, il te faut ton mot de passe. Si tu n'en as pas, utilise « Mot de passe oublié » ou demande à l'atelier."),
    # --- Bambuddy ---
    "Bambuddy (optional)": ("Bambuddy (optional)", "Bambuddy (facultatif)"),
    "Filamente, Farben und Preise aus Bambuddy übernehmen. Der API-Schlüssel braucht nur das Recht „Read Status“. Er wird verschlüsselt gespeichert. Die Synchronisierung stellst du unter „Filamente“ ein.":
        ("Import filaments, colours and prices from Bambuddy. The API key only needs “Read Status” permission and is stored encrypted. Configure sync under “Filaments”.",
         "Importe les filaments, les couleurs et les prix depuis Bambuddy. La clé API, enregistrée chiffrée, nécessite seulement le droit « Read Status ». Configure la synchronisation sous « Filaments »."),
    "Adresse von Bambuddy": ("Bambuddy address", "Adresse de Bambuddy"),
    "API-Schlüssel": ("API key", "Clé API"),
    "Jetzt synchronisieren": ("Sync now", "Synchroniser maintenant"),
    "Synchronisieren alle": ("Sync every", "Synchroniser toutes les"),
    "Aus Spoolman übernehmen alle": ("Import from Spoolman every", "Importer depuis Spoolman toutes les"),
    "Letzter Spoolman-Abgleich fehlgeschlagen.": ("Last Spoolman import failed.", "Dernier import depuis Spoolman échoué."),
    "Nach dem ersten Import kannst du einen automatischen Abgleich einstellen.":
        ("After the first import you can set up an automatic import.", "Après le premier import, tu peux régler un import automatique."),
    "Minuten (0 = aus)": ("minutes (0 = off)", "minutes (0 = désactivé)"),
    "Preis pro Sorte": ("Price per material", "Prix par matériau"),
    "Höchster Spulenpreis pro kg": ("Highest spool price per kg", "Prix par kg le plus élevé"),
    "Median der Spulenpreise pro kg": ("Median spool price per kg", "Prix médian par kg"),
    "Manuelle Preise bleiben erhalten.": ("Manually entered prices are kept.", "Les prix saisis manuellement sont conservés."),
    "Niedriger Bestand": ("Low stock", "Stock faible"),
    "{n} nicht verfügbare Farben ausgeblendet.":
        ("{n} unavailable colours hidden.", "{n} couleurs indisponibles masquées."),
    "{n} Preise aktualisiert.": ("{n} prices updated.", "{n} prix mis à jour."),
    "Letzte Bambuddy-Synchronisierung fehlgeschlagen.": ("Last Bambuddy sync failed.", "Échec de la dernière synchronisation Bambuddy."),
    "Bambuddy-Einstellungen konnten nicht gelesen werden. Farben wurden synchronisiert. Preise wurden beibehalten.":
        ("Could not read Bambuddy settings. Colours were synced and prices were kept.",
         "Impossible de lire les paramètres Bambuddy. Les couleurs ont été synchronisées et les prix conservés."),
    "Die Einstellungen wurden während des Abrufs geändert.":
        ("The settings changed while the data was being fetched.", "Les paramètres ont changé pendant la récupération des données."),
    "Synchronisierung läuft bereits oder die Verbindung wurde geändert.":
        ("A sync is already running or the connection changed.",
         "Une synchronisation est en cours ou la connexion a changé."),
    "Abruf von Bambuddy fehlgeschlagen:": ("Could not read from Bambuddy:", "Impossible de lire Bambuddy :"),
    "Aus Bambuddy übernommen: {n} neue Farben.": ("Imported from Bambuddy: {n} new colours.", "Importé depuis Bambuddy : {n} nouvelles couleurs."),
    "Übersprungen (unbekannte Sorte oder keine Farbe):": ("Skipped (unknown type or no colour):", "Ignoré (type inconnu ou sans couleur) :"),
    # --- Push-Nachricht an die Werkstatt über ntfy ---
    "Push-Nachricht über ntfy": ("Push notification via ntfy", "Notification push via ntfy"),
    "Statt oder zusätzlich zur Mail: eine Nachricht aufs Handy über ntfy (ntfy.sh oder dein eigener Server), sobald ein Freund einen Druckwunsch einreicht oder eine Rückfrage schreibt. Trag die Adresse deines Themas ein. Für ein geschütztes Thema einen Zugangstoken (tk_…) oder Benutzer:Passwort, wird verschlüsselt gespeichert und nie wieder angezeigt. Leer = keine Push-Nachrichten.":
        ("Instead of or in addition to e-mail: a message on your phone via ntfy (ntfy.sh or your own server) whenever a friend submits a print request or asks a question. Enter the address of your topic. For a protected topic, add an access token (tk_…) or user:password, it is stored encrypted and never shown again. Empty = no push notifications.",
         "À la place de l'e-mail ou en plus : un message sur ton téléphone via ntfy (ntfy.sh ou ton propre serveur) dès qu'un ami envoie une demande d'impression ou pose une question. Saisis l'adresse de ton sujet. Pour un sujet protégé, ajoute un jeton d'accès (tk_…) ou utilisateur:mot de passe, il est enregistré chiffré et n'est plus jamais affiché. Vide = pas de notifications push."),
    "Adresse des Themas": ("Topic address", "Adresse du sujet"),
    "Zugang (optional)": ("Access (optional)", "Accès (facultatif)"),
    "Push-Nachrichten pausieren (Adresse bleibt gespeichert)": ("Pause push notifications (address stays saved)",
                                                                "Mettre les notifications push en pause (l'adresse reste enregistrée)"),
    "Nutzen mehrere Personen dieses Gerät, schalte Push vor dem Abmelden aus.": ("If several people use this device, turn push off before you sign out.", "Si plusieurs personnes utilisent cet appareil, désactive le push avant de te déconnecter."),
    "Push im Browser": ("Push in the browser", "Push dans le navigateur"),
    "Push auf diesem Gerät einschalten": ("Turn on push on this device", "Activer les notifications push sur cet appareil"),
    "Push auf diesem Gerät ausschalten": ("Turn off push on this device", "Désactiver les notifications push sur cet appareil"),
    "Meldungen direkt auf dieses Gerät, ohne weitere App und ohne Konto bei einem Dienst. Du schaltest es je Gerät ein. Pause und Meldungsstufe von oben gelten auch hier.":
        ("Notifications straight to this device, with no extra app and no account with any service. You turn it on per device. The pause and notification level above apply here too.",
         "Des notifications directement sur cet appareil, sans autre application ni compte auprès d’un service. Tu l’actives appareil par appareil. La pause et le niveau de notification ci-dessus s’appliquent aussi ici."),
    "Neue Druckwünsche und Rückfragen direkt auf dieses Gerät, ohne Mail und ohne weitere App. Schalte es auf jedem Gerät ein, auf dem du es haben willst. Freunde schalten es in ihrem Profil ein. Es braucht HTTPS; auf dem iPhone muss die App zuerst zum Home-Bildschirm hinzugefügt sein.":
        ("New print requests and questions straight to this device, with no mail and no extra app. Turn it on on every device where you want it. Friends turn it on in their profile. It needs HTTPS; on an iPhone the app must first be added to the home screen.",
         "Les nouvelles demandes d’impression et questions directement sur cet appareil, sans e-mail ni autre application. Active-le sur chaque appareil où tu le souhaites. Les amis l’activent dans leur profil. Il faut HTTPS ; sur iPhone, l’application doit d’abord être ajoutée à l’écran d’accueil."),
    "Geräte der Werkstatt: {n}": ("Workshop devices: {n}", "Appareils de l’atelier : {n}"),
    "Push-Nachrichten pausieren (Geräte bleiben angemeldet)": ("Pause push notifications (devices stay registered)", "Mettre les notifications push en pause (les appareils restent enregistrés)"),
    "Push geht nur über HTTPS und in einem Browser mit Push-Unterstützung. Auf dem iPhone: die App zuerst zum Home-Bildschirm hinzufügen (ab iOS 16.4).":
        ("Push only works over HTTPS and in a browser that supports it. On an iPhone, add the app to the home screen first (iOS 16.4 or later).",
         "Les notifications push ne fonctionnent qu’en HTTPS et dans un navigateur compatible. Sur iPhone, ajoute d’abord l’application à l’écran d’accueil (iOS 16.4 ou plus récent)."),
    "Meldungen sind im Browser blockiert. Erlaube sie in den Einstellungen für diese Seite.":
        ("Notifications are blocked in the browser. Allow them in the settings for this site.", "Les notifications sont bloquées dans le navigateur. Autorise-les dans les réglages de ce site."),
    "Das hat nicht geklappt. Bitte noch einmal versuchen.": ("That did not work. Please try again.", "Cela n’a pas fonctionné. Réessaie."),
    "Testnachricht senden": ("Send test message", "Envoyer un message de test"),
    "Testnachricht ist raus.": ("Test message sent.", "Message de test envoyé."),
    "Versand fehlgeschlagen:": ("Sending failed:", "Échec de l'envoi :"),
    "Das sieht nicht wie die Adresse eines ntfy-Themas aus, z. B. https://ntfy.example.org/druck.":
        ("That doesn't look like the address of an ntfy topic, e.g. https://ntfy.example.org/print.",
         "Cela ne ressemble pas à l'adresse d'un sujet ntfy, par ex. https://ntfy.example.org/impression."),
    "Testnachricht von PleasePrintit": ("Test message from PleasePrintit", "Message de test de PleasePrintit"),
    "Klappt! Hier meldet sich PleasePrintit bei neuen Druckwünschen und Rückfragen.":
        ("It works! PleasePrintit will notify you here about new print requests and questions.",
         "Ça marche ! PleasePrintit te préviendra ici des nouvelles demandes d'impression et des questions."),
    "Neuer Druckwunsch von {name}": ("New print request from {name}", "Nouvelle demande d'impression de {name}"),
    # --- Rückfragen und interne Notiz am Auftrag ---
    "Rückfragen": ("Questions", "Questions"),
    "Nachricht": ("Message", "Message"),
    "Senden": ("Send", "Envoyer"),
    "Noch keine Nachrichten. Fragen zum Auftrag kannst du hier stellen, die andere Seite bekommt eine Mail.":
        ("No messages yet. Ask questions about this request here; the other side gets an e-mail.",
         "Pas encore de messages. Pose ici tes questions sur la demande ; l'autre côté reçoit un e-mail."),
    "z. B. Geht das auch in Schwarz?": ("e.g. Could this be done in black?", "p. ex. C'est possible en noir ?"),
    "Neuer Kommentar von {name}": ("New comment from {name}", "Nouveau commentaire de {name}"),
    "Neue Nachricht von der Werkstatt": ("New message from the workshop", "Nouveau message de l'atelier"),
    "Interne Notiz": ("Internal note", "Note interne"),
    "Gib dem Token einen Namen und mindestens eine Berechtigung.": ("Give the token a name and at least one permission.", "Donne un nom au jeton et au moins une autorisation."),
    "Schnittstelle (API)": ("Interface (API)", "Interface (API)"),
    "Mit einem Token kann ein anderes Programm (z. B. ein Skript am Drucker) Status und gemessenen Verbrauch melden. Der Token gilt nur für die angehakten Berechtigungen und nur über den Header „Authorization: Bearer …“. Er wird nur beim Anlegen angezeigt, gespeichert wird allein ein Fingerabdruck davon.":
        ("With a token, another program (e.g. a script at the printer) can report status and measured consumption. The token only works for the checked permissions and only via the header “Authorization: Bearer …”. It is shown only when created; only a fingerprint of it is stored.",
         "Avec un jeton, un autre programme (p. ex. un script sur l’imprimante) peut signaler l’état et la consommation mesurée. Le jeton ne vaut que pour les autorisations cochées et seulement via l’en-tête « Authorization: Bearer … ». Il n’est affiché qu’à la création ; seule une empreinte est enregistrée."),
    "Neuer Token, jetzt kopieren, er wird nicht noch einmal angezeigt:": ("New token, copy it now, it will not be shown again:", "Nouveau jeton, copie-le maintenant, il ne sera plus affiché :"),
    "angelegt {at}": ("created {at}", "créé {at}"),
    "zuletzt benutzt {at}": ("last used {at}", "dernière utilisation {at}"),
    "Widerrufen": ("Revoke", "Révoquer"),
    "Noch kein Token.": ("No token yet.", "Pas encore de jeton."),
    "Token anlegen": ("Create token", "Créer un jeton"),
    "Gewicht (gemessen)": ("Weight (measured)", "Poids (mesuré)"),
    "Kosten (gemessen)": ("Cost (measured)", "Coût (mesuré)"),
    "Webhook": ("Webhook", "Webhook"),
    "Die App meldet sich bei dieser Adresse, wenn etwas passiert (z. B. bei Home Assistant oder n8n). Jede Meldung ist mit dem Geheimnis signiert (Kopfzeile X-PPP-Signature). Schlägt die Zustellung fehl, versucht die App es etwa 22 Stunden lang weiter.":
        ("The app contacts this address when something happens (e.g. Home Assistant or n8n). Every message is signed with the secret (header X-PPP-Signature). If delivery fails, the app keeps trying for about 22 hours.",
         "L’application contacte cette adresse quand quelque chose se passe (p. ex. Home Assistant ou n8n). Chaque message est signé avec le secret (en-tête X-PPP-Signature). Si l’envoi échoue, l’application réessaie pendant environ 22 heures."),
    "Neues Geheimnis, jetzt kopieren, es wird nicht noch einmal angezeigt:": ("New secret, copy it now, it will not be shown again:", "Nouveau secret, copiez-le maintenant, il ne sera plus affiché :"),
    "Neues Geheimnis": ("New secret", "Nouveau secret"),
    "Letzte Zustellungen": ("Latest deliveries", "Dernières livraisons"),
    "zugestellt": ("delivered", "livré"), "aufgegeben": ("given up", "abandonné"), "Adresse": ("Address", "Adresse"),
    "Das sieht nicht wie eine Webhook-Adresse aus, z. B. http://192.168.1.10:8123/api/webhook/druck.":
        ("That does not look like a webhook address, e.g. http://192.168.1.10:8123/api/webhook/druck.",
         "Cela ne ressemble pas à une adresse de webhook, p. ex. http://192.168.1.10:8123/api/webhook/druck."),
    "Druck läuft seit {at}": ("Printing since {at}", "Impression en cours depuis {at}"),
    "Letzter Druck fehlgeschlagen ({at})": ("Last print failed ({at})", "Dernière impression échouée ({at})"),
    "Fehldrucke (nicht berechnet)": ("Failed prints (not charged)", "Impressions ratées (non facturées)"),
    "Druck fehlgeschlagen": ("Print failed", "Impression échouée"),
    "Hinweis für die Werkstatt": ("Note for the workshop", "Note pour l’atelier"),
    "{name} hat den Hinweis geändert": ("{name} changed the note", "{name} a modifié la note"),
    "{name} hat den Hinweis entfernt": ("{name} removed the note", "{name} a supprimé la note"),
    "Die Werkstatt hat den Hinweis geändert": ("The workshop changed the note", "L’atelier a modifié la note"),
    "Die Werkstatt hat den Hinweis entfernt": ("The workshop removed the note", "L’atelier a supprimé la note"),
    "Verlauf ({n})": ("History ({n})", "Historique ({n})"),
    "Vorher": ("Before", "Avant"), "Danach": ("After", "Après"),
    "(leer)": ("(empty)", "(vide)"), "(entfernt)": ("(removed)", "(supprimé)"),
    "Keine Eile – mach es einfach, wenn du dazu kommst": ("No rush, whenever you get to it", "Pas de précipitation, quand tu veux"),
    # --- Warteschlange, Nochmal drucken, Foto ---
    "Platz {n} in der Warteschlange": ("Position {n} in the queue", "Position {n} dans la file d'attente"),
    "Die gewählte Filamentfarbe ist nicht mehr verfügbar.":
        ("The selected filament colour is no longer available.", "La couleur de filament sélectionnée n’est plus disponible."),
    "Nochmal drucken": ("Print again", "Imprimer à nouveau"),
    "Foto vom fertigen Druck": ("Photo of the finished print", "Photo de l'impression terminée"),
    "Foto ersetzen": ("Replace photo", "Remplacer la photo"),
    "Foto hochladen": ("Upload photo", "Téléverser la photo"),
    "Der Freund sieht es im Auftrag und bekommt es mit der Mail „Gedruckt“.":
        ("Your friend sees it on the request and gets it with the “Printed” e-mail.",
         "Ton ami la voit dans la demande et la reçoit avec l'e-mail « Imprimé »."),
    "(sieht nur die Werkstatt)": ("(only the workshop sees this)", "(visible uniquement par l'atelier)"),
    "z. B. 0,2 mm, mit Stützen, Platte 2": ("e.g. 0.2 mm, with supports, plate 2", "p. ex. 0,2 mm, avec supports, plateau 2"),
    "(optional)": ("(optional)", "(facultatif)"),
    "oder": ("or", "ou"),
    "ich": ("me", "moi"),
    "Gespeichert.": ("Saved.", "Enregistré."),

    # --- Status ---
    "Neu": ("New", "Nouveau"),
    "Eingereicht": ("Submitted", "Envoyé"),
    "Geplant": ("Planned", "Planifié"),
    "Gedruckt": ("Printed", "Imprimé"),
    "Abholung": ("Pickup", "Retrait"),
    "Abgeholt": ("Picked up", "Récupéré"),
    "Unterwegs": ("On its way", "En route"),
    "Zugestellt": ("Delivered", "Livré"),
    "Abgelehnt": ("Declined", "Refusé"),
    "Status": ("Status", "Statut"),

    # --- Anmeldung, Einladung, Passwort ---
    "Deine Druckwünsche. Sortiert statt im Chat.": ("Your print requests. Sorted, not lost in chat.",
                                                    "Tes demandes d’impression. Triées, pas perdues dans le chat."),
    "Link oder Datei einreichen, Farbe wählen, Status verfolgen – die Werkstatt erledigt den Rest.":
        ("Send a link or file, pick a colour, follow the status – the workshop does the rest.",
         "Envoie un lien ou un fichier, choisis une couleur, suis le statut – l’atelier s’occupe du reste."),
    "Privat -- nur auf Einladung": ("Private -- invite only", "Privé -- sur invitation"),
    "Anmelden": ("Sign in", "Se connecter"),
    "Melde dich an, dann geht es direkt weiter – genau dorthin, wo du hinwolltest.":
        ("Sign in and you’ll go straight to where you wanted to be.",
         "Connecte-toi et tu arriveras directement là où tu voulais aller."),
    "Name": ("Name", "Nom"),
    "Passwort": ("Password", "Mot de passe"),
    "Passwort vergessen?": ("Forgot your password?", "Mot de passe oublié ?"),
    "Noch kein Konto? Du brauchst einen Einladungslink von der Werkstatt.":
        ("No account yet? You need an invite link from the workshop.",
         "Pas encore de compte ? Il te faut un lien d’invitation de l’atelier."),
    "Passwort vergessen": ("Forgot password", "Mot de passe oublié"),
    "Kein Problem.": ("No problem.", "Pas de souci."),
    "Wenn zu deinen Angaben eine E-Mail-Adresse hinterlegt ist, ist jetzt ein Link unterwegs.":
        ("If there is an email address for what you entered, a link is on its way.",
         "Si une adresse e-mail correspond à ta saisie, un lien est en route."),
    "Der Link gilt 24 Stunden. Schau auch im Spam-Ordner nach.":
        ("The link is valid for 24 hours. Check your spam folder too.",
         "Le lien est valable 24 heures. Pense à vérifier tes spams."),
    "Keine Mail bekommen? Dann hast du vermutlich keine Adresse im Profil hinterlegt – frag die Werkstatt nach einem Passwort-Link.":
        ("No email? You probably haven’t added an address to your profile – ask the workshop for a password link.",
         "Pas d’e-mail ? Tu n’as sans doute pas d’adresse dans ton profil – demande un lien à l’atelier."),
    "Gib deinen Namen oder deine E-Mail-Adresse ein. Hast du im Profil eine Adresse hinterlegt, schicken wir dir einen Link zum Zurücksetzen.":
        ("Enter your name or email address. If your profile has an address, we’ll send you a reset link.",
         "Saisis ton nom ou ton adresse e-mail. Si ton profil contient une adresse, on t’envoie un lien de réinitialisation."),
    "Name oder E-Mail": ("Name or email", "Nom ou e-mail"),
    "Link schicken": ("Send link", "Envoyer le lien"),
    "Keine E-Mail hinterlegt? Die Werkstatt kann dir einen Passwort-Link schicken.":
        ("No email saved? The workshop can send you a password link.",
         "Pas d’e-mail enregistré ? L’atelier peut t’envoyer un lien."),
    "Frag die Werkstatt – sie schickt dir einen Link, mit dem du ein neues Passwort setzen kannst.":
        ("Ask the workshop – they’ll send you a link to set a new password.",
         "Demande à l’atelier – il t’enverra un lien pour choisir un nouveau mot de passe."),
    "Zur Anmeldung": ("Back to sign in", "Retour à la connexion"),
    "Einladung": ("Invitation", "Invitation"),
    "Willkommen!": ("Welcome!", "Bienvenue !"),
    "Wähle einen Namen und ein Passwort, dann kannst du Druckwünsche einreichen.":
        ("Choose a name and a password, then you can send print requests.",
         "Choisis un nom et un mot de passe, puis tu pourras envoyer des demandes d’impression."),
    "3–30 Zeichen: Buchstaben, Ziffern, Punkt, Strich": ("3–30 characters: letters, digits, dot, dash",
                                                          "3 à 30 caractères : lettres, chiffres, point, tiret"),
    "mindestens 8 Zeichen": ("at least 8 characters", "au moins 8 caractères"),
    "Konto anlegen": ("Create account", "Créer le compte"),
    "Neues Passwort": ("New password", "Nouveau mot de passe"),
    "Hallo {name}!": ("Hi {name}!", "Salut {name} !"),
    "Wähle ein neues Passwort. Danach bist du direkt angemeldet.":
        ("Choose a new password. You’ll be signed in right after.",
         "Choisis un nouveau mot de passe. Tu seras connecté juste après."),
    "Passwort speichern": ("Save password", "Enregistrer le mot de passe"),

    # --- Auftragsliste ---
    "Werkstatt -- Warteschlange": ("Workshop -- queue", "Atelier -- file d’attente"),
    "Hallo {name}": ("Hi {name}", "Salut {name}"),
    "Meine Aufträge": ("My requests", "Mes demandes"),
    "Alle Aufträge": ("All requests", "Toutes les demandes"),
    "Neuer Auftrag": ("New request", "Nouvelle demande"),
    "Nach Status filtern": ("Filter by status", "Filtrer par statut"),
    "Alle": ("All", "Toutes"),
    "Titel, Link, Datei oder Freund …": ("Title, link, file or friend …", "Titre, lien, fichier ou ami …"),
    "Suchen": ("Search", "Rechercher"),
    "Person": ("Person", "Personne"),
    "Alle Personen": ("Everyone", "Tout le monde"),
    "Ich selbst": ("Myself", "Moi-même"),
    "Art": ("Type", "Type"),
    "Links & Dateien": ("Links & files", "Liens et fichiers"),
    "Nur Links": ("Links only", "Liens uniquement"),
    "Nur Dateien": ("Files only", "Fichiers uniquement"),
    "Filtern": ("Filter", "Filtrer"),
    "{n} Stück": ("{n} pcs", "{n} pièce(s)"),
    "Nichts gefunden": ("Nothing found", "Rien trouvé"),
    "Keine Aufträge passen zu diesem Filter.": ("No requests match this filter.", "Aucune demande ne correspond à ce filtre."),
    "Filter zurücksetzen": ("Reset filter", "Réinitialiser le filtre"),
    "Noch nichts in der Warteschlange": ("Nothing in the queue yet", "Rien dans la file pour l’instant"),
    "Ein Link (Printables, Instagram, Etsy …) oder eine STL-, 3MF- oder STEP-Datei genügt.":
        ("A link (Printables, Instagram, Etsy …) or an STL, 3MF or STEP file is all it takes.",
         "Un lien (Printables, Instagram, Etsy …) ou un fichier STL, 3MF ou STEP suffit."),
    "Ersten Wunsch einreichen": ("Send your first request", "Envoyer ta première demande"),

    # --- Neuer Auftrag ---
    "Was soll gedruckt werden?": ("What should be printed?", "Que faut-il imprimer ?"),
    "Modell": ("Model", "Modèle"),
    "Link zum Modell": ("Link to the model", "Lien vers le modèle"),
    "Egal woher: Printables, MakerWorld, Thingiverse, aber auch Instagram, TikTok, Etsy, Amazon …":
        ("From anywhere: Printables, MakerWorld, Thingiverse, but also Instagram, TikTok, Etsy, Amazon …",
         "D’où tu veux : Printables, MakerWorld, Thingiverse, mais aussi Instagram, TikTok, Etsy, Amazon …"),
    "Vorschau klappt nicht? Eigenes Bild und Titel angeben":
        ("Preview not working? Add your own image and title", "L’aperçu ne marche pas ? Ajoute ta propre image et ton titre"),
    "Bild zum Link": ("Image for the link", "Image pour le lien"),
    "(optional, JPG, PNG, GIF oder WebP bis 5 MB)":
        ("(optional, JPG, PNG, GIF or WebP up to 5 MB)", "(facultatif, JPG, PNG, GIF ou WebP jusqu’à 5 Mo)"),
    "Manche Seiten (z. B. MakerWorld) verbieten den automatischen Abruf. Dann gibst du Titel (unten) und Bild selbst an.":
        ("Some sites (e.g. MakerWorld) forbid automatic fetching. Then enter the title (below) and an image yourself.",
         "Certains sites (p. ex. MakerWorld) interdisent la récupération automatique. Indique alors toi-même le titre (en bas) et une image."),
    "STL, 3MF oder STEP hierher ziehen": ("Drop an STL, 3MF or STEP here", "Dépose un STL, 3MF ou STEP ici"),
    "Druckbereich der Werkstatt: max. {dims} mm": ("Workshop build volume: max. {dims} mm",
                                                   "Volume d’impression de l’atelier : max. {dims} mm"),
    "(0 = beliebig)": ("(0 = any)", "(0 = illimité)"),
    "Filament & Farbe": ("Filament & colour", "Filament et couleur"),
    "Filament und Farbe": ("Filament and colour", "Filament et couleur"),
    "„Random“ heißt: Die Werkstatt sucht die Farbe aus.": ("“Random” means the workshop picks the colour.",
                                                           "« Au hasard » : l’atelier choisit la couleur."),
    "Tipp: Unter Einstellungen legst du Filamente und Farben an, aus denen Freunde wählen.":
        ("Tip: add the filaments and colours friends can choose from in the settings.",
         "Astuce : ajoute dans les réglages les filaments et couleurs parmi lesquels tes amis choisissent."),
    "Stückzahl & Titel": ("Quantity & title", "Quantité et titre"),
    "Stückzahl": ("Quantity", "Quantité"),
    "Titel": ("Title", "Titre"),
    "sonst aus Link oder Dateiname": ("otherwise taken from link or file name", "sinon tiré du lien ou du nom de fichier"),
    "Auftrag einreichen": ("Send request", "Envoyer la demande"),
    "Random": ("Random", "Au hasard"),
    "Random – freie Wahl": ("Random – your choice", "Au hasard – à ton choix"),

    # --- Auftrag (Detail) ---
    "Auftrag": ("Request", "Demande"),
    "eingereicht {at}": ("submitted {at}", "envoyée le {at}"),
    "Von": ("From", "De"),
    "Filament": ("Filament", "Filament"),
    "Datei": ("File", "Fichier"),
    "Link": ("Link", "Lien"),
    "Maße": ("Dimensions", "Dimensions"),
    "Volumen": ("Volume", "Volume"),
    "Gewicht": ("Weight", "Poids"),
    "(gesamt)": ("(total)", "(total)"),
    "Kosten (Schätzung)": ("Cost (estimate)", "Coût (estimation)"),
    "Nur Material": ("Materials only", "Matériaux uniquement"),
    "Gesamtkosten": ("Full", "Coût complet"),
    "Anzeige im Auftrag": ("Order display", "Affichage dans la demande"),
    "Preisberechnung": ("Price calculation", "Calcul du prix"),
    "Einfach": ("Simple", "Simple"),
    "Erweitert": ("Advanced", "Avancé"),
    "Einfach rechnet den pauschalen Werkstattaufschlag auf die Materialkosten. Erweitert berechnet die einzelnen Kosten für die Schätzung.":
        ("Simple adds the workshop surcharge to materials. Advanced estimates each cost separately.",
         "Le mode simple ajoute la majoration de l’atelier aux matériaux. Le mode avancé estime chaque coût séparément."),
    "Filamentaufschlag": ("Filament surcharge", "Majoration du filament"),
    "Strom": ("Electricity", "Électricité"),
    "Arbeit": ("Labor", "Main-d’œuvre"),
    "Anteil der Filament- und Arbeitskosten": ("Share of filament and labor costs", "Part des coûts de filament et de main-d’œuvre"),
    "Zeit": ("Time", "Durée"),
    "Mittlere Druckerleistung": ("Average printer power", "Puissance moyenne de l’imprimante"),
    "Strompreis": ("Electricity rate", "Tarif de l’électricité"),
    "Arbeitsanteil an der Druckzeit": ("Labor share of print time", "Part de travail dans le temps d’impression"),
    "Stundensatz": ("Labor rate", "Tarif horaire"),
    "Maschine und Wartung": ("Machine & upkeep", "Machine et entretien"),
    "Mittlere Druckrate": ("Average print rate", "Cadence d’impression moyenne"),
    "Rechne aus einem typischen Slicer-Auftrag Filament in Gramm geteilt durch Druckstunden. Die Druckzeit kann pro Auftrag überschrieben werden.":
        ("For a typical sliced job, divide filament grams by print hours. You can override the time on any order.",
         "Pour un travail type, divise les grammes de filament par les heures d’impression. Tu peux modifier la durée de chaque demande."),
    "Druckzeit (Schätzung)": ("Print time (estimate)", "Temps d’impression (estimation)"),
    "Für die Gesamtkosten fehlt noch die Druckzeit.": ("The full estimate needs a print time.", "Le coût complet nécessite un temps d’impression."),
    "Druckzeit überschreiben (h:mm)": ("Override print time (h:mm)", "Modifier le temps d’impression (h:mm)"),
    "Zeit für den gesamten Auftrag. Leer verwendet die mittlere Druckrate.":
        ("Use the total time for the order. Leave blank to use the average print rate.",
         "Indique la durée totale de la demande. Laisse vide pour utiliser la cadence moyenne."),
    "Bitte die Druckzeit als Stunden und Minuten eingeben, z. B. 2:30.":
        ("Enter the print time as hours and minutes, for example 2:30.",
         "Indique le temps d’impression en heures et minutes, par exemple 2:30."),
    "Für einen Preis trag in den Einstellungen den Preis pro kg ein.":
        ("For a price, enter the price per kg in the settings.",
         "Pour obtenir un prix, saisis le prix au kg dans les réglages."),
    "Vorschau von {site}": ("Preview from {site}", "Aperçu de {site}"),
    "Vorschau deines Modells": ("Preview of your model", "Aperçu de ton modèle"),
    "Leider nicht – warum?": ("Sorry, not this time – why?", "Désolé, pas cette fois – pourquoi ?"),
    "Leider nicht": ("Sorry, not this time", "Désolé, pas cette fois"),
    "Die Werkstatt kann diesen Wunsch nicht drucken.": ("The workshop can’t print this request.",
                                                        "L’atelier ne peut pas imprimer cette demande."),
    "Mit anderem Filament neu einreichen": ("Resubmit with a different filament", "Renvoyer avec un autre filament"),
    "Dein Modell wird übernommen – du musst nichts neu hochladen. Es bekommt eine neue Auftragsnummer.":
        ("Your model is carried over – no need to upload again. It gets a new request number.",
         "Ton modèle est repris – rien à renvoyer. Il reçoit un nouveau numéro de demande."),
    "Neu einreichen": ("Resubmit", "Renvoyer"),
    "Neu eingereicht als #{nr}": ("Resubmitted as #{nr}", "Renvoyée sous le n° {nr}"),
    "Neuen Wunsch einreichen": ("Send a new request", "Envoyer une nouvelle demande"),
    "Mit anderem Filament neu eingereicht als": ("Resubmitted with a different filament as",
                                                 "Renvoyée avec un autre filament sous le n°"),
    "Abgelehnt: {reason}": ("Declined: {reason}", "Refusée : {reason}"),
    "Der Freund liest: „{text}“": ("Your friend reads: “{text}”", "Ton ami lit : « {text} »"),
    "Modell wird geladen …": ("Loading model …", "Chargement du modèle …"),
    "Ziehen zum Drehen -- Mausrad oder zwei Finger zum Zoomen": ("Drag to rotate -- scroll or pinch to zoom",
                                                                 "Glisse pour tourner -- molette ou deux doigts pour zoomer"),
    "Status setzen": ("Set status", "Changer le statut"),
    "Ablehnen mit Grund": ("Decline with a reason", "Refuser avec un motif"),
    "(ein Klick genügt)": ("(one click is enough)", "(un clic suffit)"),
    "Freitext": ("Free text", "Texte libre"),
    "(sieht der Freund genau so)": ("(your friend sees it exactly like this)", "(ton ami le verra tel quel)"),
    "z. B. Lass uns kurz telefonieren": ("e.g. Let’s have a quick call", "p. ex. Appelle-moi vite fait"),
    "Mit Freitext ablehnen": ("Decline with free text", "Refuser avec ce texte"),
    "Datei herunterladen": ("Download file", "Télécharger le fichier"),
    "Link öffnen": ("Open link", "Ouvrir le lien"),
    "3D-Datei hinterlegen": ("Attach 3D file", "Joindre un fichier 3D"),
    "STL, 3MF oder STEP": ("STL, 3MF or STEP", "STL, 3MF ou STEP"),
    "(bis 100 MB)": ("(up to 100 MB)", "(jusqu’à 100 Mo)"),
    "Datei hinterlegen": ("Attach file", "Joindre le fichier"),
    "Vorschaubild ersetzen": ("Replace preview image", "Remplacer l’aperçu"),
    "Neues Bild": ("New image", "Nouvelle image"),
    "Auch das Foto vom fertigen Druck ersetzen": ("Also replace the photo of the finished print",
                                                  "Remplacer aussi la photo de l’impression terminée"),
    "(JPG, PNG, GIF oder WebP, bis 5 MB)": ("(JPG, PNG, GIF or WebP, up to 5 MB)", "(JPG, PNG, GIF ou WebP, jusqu’à 5 Mo)"),
    "Bild ersetzen": ("Replace image", "Remplacer l’image"),
    "Auftrag ändern": ("Edit request", "Modifier la demande"),
    "Auftrag löschen": ("Delete request", "Supprimer la demande"),
    "Geht, solange die Werkstatt den Auftrag nicht eingeplant hat. Sie bekommt eine Meldung.": ("Possible until the workshop has scheduled the request. The workshop gets notified.", "Possible tant que l'atelier n'a pas planifié la demande. L'atelier est averti."),
    "Änderungen speichern": ("Save changes", "Enregistrer les modifications"),
    "Der Auftrag und seine Dateien werden endgültig gelöscht. Die Werkstatt bekommt eine Meldung.": ("The request and its files will be deleted for good. The workshop gets notified.", "La demande et ses fichiers seront supprimés définitivement. L'atelier est averti."),
    "Endgültig löschen": ("Delete for good", "Supprimer définitivement"),
    "Die Werkstatt hat schon einen Preis genannt. Bitte schreib ihr einen Kommentar.": ("The workshop has already named a price. Please leave it a comment.", "L’atelier a déjà indiqué un prix. Écris-lui un commentaire."),
    "Der Auftrag ist schon eingeplant und lässt sich nicht mehr ändern.": ("The request is already scheduled and can no longer be changed.", "La demande est déjà planifiée et ne peut plus être modifiée."),
    "Der Auftrag ist schon eingeplant und lässt sich nicht mehr löschen.": ("The request is already scheduled and can no longer be deleted.", "La demande est déjà planifiée et ne peut plus être supprimée."),
    "Der Auftrag ist schon bezahlt. Bitte schreib der Werkstatt einen Kommentar.": ("The request is already paid. Please leave the workshop a comment.", "La demande est déjà payée. Écris un commentaire à l'atelier."),
    "{name} hat einen Auftrag geändert": ("{name} changed a request", "{name} a modifié une demande"),
    "{name} hat einen Auftrag gelöscht": ("{name} deleted a request", "{name} a supprimé une demande"),
    "Titel ändern": ("Change title", "Modifier le titre"),
    "Die Seite ist veraltet. Bitte neu laden und noch einmal versuchen.": ("This page is out of date. Please reload and try again.", "Cette page est périmée. Veuillez la recharger et réessayer."),
    "Bitte einen Titel eingeben.": ("Please enter a title.", "Veuillez saisir un titre."),
    "(JPG, PNG, GIF oder WebP, bis 5 MB; oder mit Strg+V einfügen)": ("(JPG, PNG, GIF or WebP, up to 5 MB; or paste with Ctrl+V)", "(JPG, PNG, GIF ou WebP, jusqu’à 5 Mo ; ou coller avec Ctrl+V)"),
    "(optional, JPG, PNG, GIF oder WebP bis 5 MB; oder mit Strg+V einfügen)": ("(optional, JPG, PNG, GIF or WebP up to 5 MB; or paste with Ctrl+V)", "(facultatif, JPG, PNG, GIF ou WebP jusqu’à 5 Mo ; ou coller avec Ctrl+V)"),

    # --- Ablehnungsgründe: Kurzform (gespeichert) und ausformuliert ---
    "Zu komplex": ("Too complex", "Trop complexe"),
    "Druckdauer zu lang": ("Takes too long to print", "Impression trop longue"),
    "Zu groß für den Drucker": ("Too big for the printer", "Trop grand pour l’imprimante"),
    "Filament nicht vorrätig": ("Filament not in stock", "Filament indisponible"),
    "Material zu teuer": ("Material too expensive", "Matériau trop cher"),
    "Modell fehlerhaft": ("Faulty model", "Modèle défectueux"),
    "Das Modell ist für meinen Drucker leider zu komplex – zum Beispiel wegen vieler Stützstrukturen oder sehr feiner Details.":
        ("Unfortunately the model is too complex for my printer – for example because of lots of supports or very fine details.",
         "Le modèle est malheureusement trop complexe pour mon imprimante – par exemple à cause de nombreux supports ou de détails très fins."),
    "Der Druck würde sehr lange dauern und den Drucker zu lange blockieren. Vielleicht klappt es mit einer kleineren Version?":
        ("The print would take very long and block the printer for too long. Maybe a smaller version would work?",
         "L’impression durerait très longtemps et bloquerait l’imprimante trop longtemps. Une version plus petite pourrait peut-être marcher ?"),
    "Das Modell ist größer als mein Druckbereich. Wenn es sich verkleinern oder in Teile zerlegen lässt, versuch es gern noch einmal.":
        ("The model is bigger than my build volume. If it can be scaled down or split into parts, feel free to try again.",
         "Le modèle dépasse mon volume d’impression. S’il peut être réduit ou découpé en morceaux, n’hésite pas à réessayer."),
    "Das gewünschte Filament habe ich gerade nicht da. Magst du eine andere Farbe oder ein anderes Material wählen?":
        ("I don’t have the filament you asked for right now. Would you like to pick another colour or material?",
         "Je n’ai pas le filament demandé en ce moment. Tu veux choisir une autre couleur ou un autre matériau ?"),
    "Das Material für diesen Druck wäre leider zu teuer. Lass uns kurz sprechen, ob es eine günstigere Lösung gibt.":
        ("The material for this print would unfortunately be too expensive. Let’s talk about a cheaper option.",
         "Le matériau pour cette impression serait malheureusement trop cher. Parlons-en pour trouver une solution moins chère."),
    "Die Datei hat Fehler (zum Beispiel Löcher im Modell) und lässt sich so nicht sauber drucken. Hast du vielleicht eine andere Version?":
        ("The file has errors (for example holes in the model) and can’t be printed cleanly. Do you have another version?",
         "Le fichier contient des erreurs (par exemple des trous dans le modèle) et ne s’imprime pas proprement. Tu aurais une autre version ?"),

    # --- Profil ---
    "Für dich gedruckt": ("Printed for you", "Imprimé pour toi"),
    "1 Teil": ("1 part", "1 pièce"),
    "{n} Teile": ("{n} parts", "{n} pièces"),
    "Material ca.": ("Material approx.", "Matériau env."),
    "Grobe Schätzung ohne Strom und Druckzeit – falls du dich mal mit einer Rolle Filament oder einem Kaffee revanchieren magst.":
        ("Rough estimate without electricity and print time – in case you’d like to return the favour with a spool of filament or a coffee.",
         "Estimation grossière, sans électricité ni temps d’impression – au cas où tu voudrais rendre la pareille avec une bobine de filament ou un café."),
    "Noch nichts gedruckt. Sobald ein Auftrag fertig ist, siehst du hier, was zusammengekommen ist.":
        ("Nothing printed yet. Once a request is done, you’ll see the total here.",
         "Rien d’imprimé pour l’instant. Dès qu’une demande est terminée, tu verras le total ici."),
    "Freiwillig: Trag deine Adresse ein, dann bekommst du eine Mail, sobald sich der Status eines Auftrags ändert oder die Werkstatt dir schreibt. Feld leeren = keine Mails mehr.":
        ("Optional: add your address and you’ll get an email whenever a request’s status changes or the workshop writes to you. Clear the field = no more emails.",
         "Facultatif : indique ton adresse et tu recevras un e-mail à chaque changement de statut ou quand l’atelier t’écrit. Champ vide = plus d’e-mails."),
    "E-Mail-Adresse": ("Email address", "Adresse e-mail"),
    "du@beispiel.de": ("you@example.com", "toi@exemple.fr"),
    "Testmail schicken": ("Send test email", "Envoyer un e-mail de test"),
    "Die Werkstatt hat den Mailversand noch nicht eingerichtet.": ("The workshop hasn’t set up email yet.",
                                                                   "L’atelier n’a pas encore configuré l’envoi d’e-mails."),
    "Gilt für die ganze App und für deine Status-Mails.": ("Applies to the whole app and to your status emails.",
                                                          "S’applique à toute l’application et à tes e-mails de statut."),
    "Was gespeichert wird": ("What is stored", "Ce qui est enregistré"),
    "Dein Name, dein Passwort (nur verschlüsselt), deine Aufträge mit Dateien, deine Sprache und – falls eingetragen – deine E-Mail-Adresse, dein ntfy-Thema, deine Apprise-Adresse und die Adresse deines Geräts für Push. Nur die Werkstatt sieht deine Aufträge. Diese Angaben dienen nur den Meldungen zu deinen Aufträgen und gehen nur an den Weg, den du selbst einträgst.":
        ("Your name, your password (hashed only), your requests with files, your language and – if entered – your email address, your ntfy topic, your Apprise address and your device's push address. Only the workshop sees your requests. This information is used only for notifications about your requests and goes only to the channel you enter yourself.",
         "Ton nom, ton mot de passe (uniquement chiffré), tes demandes avec fichiers, ta langue et – si tu les as saisis – ton adresse e-mail, ton sujet ntfy, ton adresse Apprise et l’adresse push de ton appareil. Seul l’atelier voit tes demandes. Ces informations ne servent qu’aux notifications de tes demandes et ne vont qu’au canal que tu saisis toi-même."),

    # --- Einstellungen ---
    "Werkstatt -- Einstellungen": ("Workshop -- settings", "Atelier -- réglages"),
    "Drucker & Material": ("Printer & material", "Imprimante et matériau"),
    "Druckbereich": ("Build volume", "Volume d’impression"),
    "Größtes Modell, das dein Drucker schafft. Freunde können größere Dateien nicht einreichen (Drehen wird berücksichtigt). Leer = keine Grenze.":
        ("Largest model your printer can handle. Friends can’t submit bigger files (rotation is taken into account). Empty = no limit.",
         "Plus grand modèle que ton imprimante peut produire. Tes amis ne peuvent pas envoyer de fichiers plus grands (la rotation est prise en compte). Vide = pas de limite."),
    "Kostenschätzung": ("Cost estimate", "Estimation des coûts"),
    "Gewicht = Modellvolumen × Dichte × Materialanteil. Ein Druck ist nicht massiv: Wände + Füllung ergeben meist 30–60 % eines Vollkörpers. Vergleiche ab und zu mit deinem Slicer und stell den Wert nach.":
        ("Weight = model volume × density × material share. A print isn’t solid: walls + infill usually come to 30–60 % of a solid body. Compare with your slicer now and then and adjust.",
         "Poids = volume du modèle × densité × part de matériau. Une impression n’est pas pleine : parois + remplissage font en général 30 à 60 % d’un volume plein. Compare de temps en temps avec ton slicer et ajuste."),
    "Materialanteil": ("Material share", "Part de matériau"),
    "MakerWorld: Titel und Bild über die Modell-Schnittstelle holen (Versuch)":
        ("MakerWorld: fetch title and image through the model API (experimental)",
         "MakerWorld : récupérer titre et image via l’API des modèles (essai)"),
    "Inoffizielle Schnittstelle. Die Nutzungsbedingungen von MakerWorld erlauben den automatischen Abruf nicht; du entscheidest selbst. Aus: Freunde geben Titel und Bild selbst an.":
        ("Unofficial API. MakerWorld’s terms of service do not allow automated fetching; the choice is yours. Off: friends enter title and image themselves.",
         "API non officielle. Les conditions d’utilisation de MakerWorld n’autorisent pas la récupération automatique ; à toi de décider. Désactivé : les amis indiquent eux-mêmes titre et image."),
    "Preis pro kg": ("Price per kg", "Prix au kg"),
    "höchster Spulenpreis": ("highest spool price", "prix de bobine le plus élevé"),
    "Durchschnitt der Spulen": ("average of the spools", "moyenne des bobines"),
    "niedrigster Spulenpreis": ("lowest spool price", "prix de bobine le plus bas"),
    "nicht übernehmen": ("don’t take over", "ne pas reprendre"),
    "auch sinkende Preise übernehmen": ("also take over lower prices", "reprendre aussi les baisses de prix"),
    "Creality K2 (Moonraker)": ("Creality K2 (Moonraker)", "Creality K2 (Moonraker)"),
    "Adresse des Druckers im LAN, z. B. http://192.168.1.50:4408. Port 4408 ist die Oberfläche des K2 und leitet an Moonraker weiter. Geslictes G-code schickst du vom Auftrag aus an den Drucker. Der API-Schlüssel ist optional, wird verschlüsselt gespeichert und nie wieder angezeigt.":
        ("Printer address on your LAN, e.g. http://192.168.1.50:4408. Port 4408 is the K2’s web UI and forwards to Moonraker. You send sliced G-code to the printer from the request. The API key is optional, stored encrypted, and never shown again.",
         "Adresse de l’imprimante sur le réseau local, p. ex. http://192.168.1.50:4408. Le port 4408 est l’interface du K2 et transmet à Moonraker. Tu envoies le G-code tranché à l’imprimante depuis la demande. La clé API est facultative, chiffrée, et n’est plus jamais affichée."),
    "Adresse des Druckers": ("Printer address", "Adresse de l’imprimante"),
    "Adresse der Kamera": ("Camera address", "Adresse de la caméra"),
    "JPEG von go2rtc, aus dem Container erreichbar. Leer = keine Bilder. go2rtc richtest du selbst ein.":
        ("JPEG from go2rtc, reachable from the container. Empty = no pictures. You set up go2rtc yourself.",
         "JPEG de go2rtc, joignable depuis le conteneur. Vide = pas d’images. Tu installes go2rtc toi-même."),
    "Das sieht nicht wie eine Kamera-Adresse aus, z. B. http://192.168.1.5:1984/api/frame.jpeg?src=k2.":
        ("That doesn’t look like a camera address, e.g. http://192.168.1.5:1984/api/frame.jpeg?src=k2.",
         "Ça ne ressemble pas à une adresse de caméra, p. ex. http://192.168.1.5:1984/api/frame.jpeg?src=k2."),
    "Livebild vom Drucker": ("Live view from the printer", "Image en direct de l’imprimante"),
    "Zeitraffer": ("Timelapse", "Accéléré"),
    "API-Schlüssel (optional)": ("API key (optional)", "Clé API (facultative)"),
    "Verbindung prüfen": ("Check connection", "Vérifier la connexion"),
    "Erreichbar, Moonraker {version}.": ("Reachable, Moonraker {version}.", "Joignable, Moonraker {version}."),
    "Das sieht nicht wie eine Drucker-Adresse aus, z. B. http://192.168.1.50:4408.":
        ("That doesn’t look like a printer address, e.g. http://192.168.1.50:4408.",
         "Ça ne ressemble pas à une adresse d’imprimante, p. ex. http://192.168.1.50:4408."),
    "Der Drucker ist nicht erreichbar.": ("The printer is not reachable.", "L’imprimante n’est pas joignable."),
    "Moonraker antwortet nicht verständlich.": ("Moonraker’s answer was not understandable.", "La réponse de Moonraker n’est pas compréhensible."),
    "Der Drucker druckt schon ({name}).": ("The printer is already printing ({name}).", "L’imprimante imprime déjà ({name})."),
    "Der Drucker hat die Anfrage abgelehnt: {msg}.": ("The printer rejected the request: {msg}.", "L’imprimante a refusé la demande : {msg}."),
    "unbekannt": ("unknown", "inconnu"),
    "Moonraker antwortet, Klipper ist nicht bereit: {state}.":
        ("Moonraker answers, Klipper is not ready: {state}.", "Moonraker répond, Klipper n’est pas prêt : {state}."),
    "Nur .gcode-Dateien bis 100 MB.": ("Only .gcode files up to 100 MB.", "Uniquement des fichiers .gcode jusqu’à 100 Mo."),
    "Erst annehmen, dann an den Drucker senden.":
        ("Accept the request before sending it to the printer.", "Accepte la demande avant de l’envoyer à l’imprimante."),
    "Trag zuerst die Adresse des Druckers unter Einstellungen ein.":
        ("Enter the printer address in Settings first.", "Indique d’abord l’adresse de l’imprimante dans les réglages."),
    "Der Drucker hat den Start abgelehnt: {msg}.": ("The printer refused to start: {msg}.", "L’imprimante a refusé de démarrer : {msg}."),
    "An den Drucker senden": ("Send to the printer", "Envoyer à l’imprimante"),
    "Druck gestartet.": ("Print started.", "Impression démarrée."),
    "G-code aus Creality Print (.gcode, bis 100 MB). Das CFS-Fach gilt nur für diesen Druck. Der Auftrag bleibt auf „geplant“, bis du ihn als gedruckt markierst.":
        ("G-code from Creality Print (.gcode, up to 100 MB). The CFS slot applies to this print only. The request stays “planned” until you mark it printed.",
         "G-code de Creality Print (.gcode, 100 Mo maximum). Le logement du CFS ne vaut que pour cette impression. La demande reste « planifiée » jusqu’à ce que tu la marques imprimée."),
    "Fach": ("Slot", "Logement"),
    "Werkzeug {n}": ("Tool {n}", "Outil {n}"),
    "im G-code: {type}": ("in the G-code: {type}", "dans le G-code : {type}"),
    "Spulenhalter": ("Spool holder", "Porte-bobine"),
    "Fach im CFS. Die Zuordnung gilt nur für diesen Druck.":
        ("CFS slot. The mapping applies to this print only.",
         "Logement du CFS. L’association ne vaut que pour cette impression."),
    "Die CFS-Fächer sind gerade nicht abrufbar. Ohne Fach startet der Druck nicht.":
        ("The CFS slots can’t be read right now. Without a slot the print does not start.",
         "Les logements du CFS ne sont pas lisibles pour le moment. Sans logement, l’impression ne démarre pas."),
    "Wähl für jede Farbe ein CFS-Fach.":
        ("Choose a CFS slot for every colour.", "Choisis un logement du CFS pour chaque couleur."),
    "Entweder alle Farben aus dem CFS oder alle vom Spulenhalter.":
        ("Either every colour from the CFS, or all of them from the spool holder.",
         "Soit toutes les couleurs depuis le CFS, soit toutes depuis le porte-bobine."),
    "Dieses CFS-Fach gibt es gerade nicht: {slot}.":
        ("This CFS slot is not available right now: {slot}.",
         "Ce logement du CFS n’est pas disponible pour le moment : {slot}."),
    "Die CFS-Fächer sind nicht abrufbar.":
        ("The CFS slots can’t be read.", "Les logements du CFS ne sont pas lisibles."),
    "Die Datei liegt auf dem Drucker, der Start mit dem Fach ist fehlgeschlagen: {msg}.":
        ("The file is on the printer, but starting with the slot failed: {msg}.",
         "Le fichier est sur l’imprimante, mais le démarrage avec le logement a échoué : {msg}."),
    "G-code-Datei": ("G-code file", "Fichier G-code"),
    "Drucker nicht erreichbar.": ("Printer not reachable.", "Imprimante injoignable."),
    "Drucker druckt {name}, {percent} %.": ("Printer is printing {name}, {percent} %.", "L’imprimante imprime {name}, {percent} %."),
    "Drucker druckt {name}.": ("Printer is printing {name}.", "L’imprimante imprime {name}."),
    "Drucker pausiert: {name}.": ("Printer paused: {name}.", "Imprimante en pause : {name}."),
    "Drucker meldet einen Fehler.": ("The printer reports an error.", "L’imprimante signale une erreur."),
    "Drucker bereit.": ("Printer ready.", "Imprimante prête."),
    "Filamente und Farben": ("Filaments and colours", "Filaments et couleurs"),
    "Freunde wählen daraus beim Einreichen. Jedes Filament hat automatisch „Random“: Dann entscheidest du die Farbe.":
        ("Friends choose from these when submitting. Every filament automatically has “Random”: then you decide the colour.",
         "Tes amis choisissent parmi ceux-ci. Chaque filament a automatiquement « Au hasard » : c’est alors toi qui choisis la couleur."),
    "Filament {name} löschen": ("Delete filament {name}", "Supprimer le filament {name}"),
    "Filament löschen": ("Delete filament", "Supprimer le filament"),
    "Preis": ("Price", "Prix"),
    "z. B. 20": ("e.g. 20", "p. ex. 20"),
    "Dichte": ("Density", "Densité"),
    "Farbe {name} löschen": ("Delete colour {name}", "Supprimer la couleur {name}"),
    "Farbe": ("Colour", "Couleur"),
    "Farbname, z. B. Schwarz": ("Colour name, e.g. Black", "Nom de couleur, p. ex. Noir"),
    "Farbname": ("Colour name", "Nom de couleur"),
    "Noch keine Filamente. Leg unten das erste an, z. B. „PLA“.": ("No filaments yet. Add the first one below, e.g. “PLA”.",
                                                                    "Pas encore de filament. Ajoute le premier ci-dessous, p. ex. « PLA »."),
    "Filament-Sorte": ("Filament type", "Type de filament"),
    "Filament-Sorte wählen …": ("Choose filament type …", "Choisis le type de filament …"),
    "Die Dichte wird passend zur Sorte vorausgefüllt. Trag noch deinen Preis pro kg ein.":
        ("The density is pre-filled for the type. Just add your price per kg.",
         "La densité est préremplie selon le type. Ajoute encore ton prix au kilo."),
    "Impressum & Datenschutz": ("Legal notice & privacy", "Mentions légales et confidentialité"),
    "Öffentlich, verlinkt auf der Anmeldeseite und unten auf jeder Seite. Name, Anschrift und E-Mail stehen verschleiert im HTML und werden erst im Browser zusammengesetzt – Adress- und Mail-Sammler finden sie so nicht.":
        ("Public, linked on the sign-in page and at the bottom of every page. Name, address and email are obfuscated in the HTML and only assembled in the browser – address and email harvesters won’t find them.",
         "Public, lié depuis la page de connexion et en bas de chaque page. Nom, adresse et e-mail sont masqués dans le HTML et assemblés seulement dans le navigateur – les collecteurs d’adresses ne les trouvent pas."),
    "Straße und Hausnummer": ("Street and number", "Rue et numéro"),
    "PLZ und Ort": ("Postcode and city", "Code postal et ville"),
    "E-Mail": ("Email", "E-mail"),
    "Telefon": ("Phone", "Téléphone"),
    "Vorname Nachname": ("First name Last name", "Prénom Nom"),
    "Musterweg 1": ("1 Example Street", "1 rue de l’Exemple"),
    "12345 Musterstadt": ("12345 Sample Town", "75000 Ville"),
    "Impressum ansehen": ("View legal notice", "Voir les mentions légales"),
    "Noch nicht gespeichert – oben steht die Vorlage. Lies sie einmal durch, pass sie an und speichere.":
        ("Not saved yet – the template is shown above. Read it once, adjust it and save.",
         "Pas encore enregistré – le modèle est affiché ci-dessus. Lis-le, adapte-le et enregistre."),
    "Datenschutz ansehen": ("View privacy page", "Voir la page confidentialité"),

    # --- Freunde verwalten ---
    "Werkstatt -- Zugänge": ("Workshop -- access", "Atelier -- accès"),
    "Einladungslink erzeugen": ("Create invite link", "Créer un lien d’invitation"),
    "Offene Einladungen": ("Open invitations", "Invitations en attente"),
    "Jeder Link funktioniert einmal und gilt {days} Tage. Kopieren und z. B. per WhatsApp schicken.":
        ("Each link works once and is valid for {days} days. Copy it and send it, e.g. via WhatsApp.",
         "Chaque lien fonctionne une fois et reste valable {days} jours. Copie-le et envoie-le, p. ex. par WhatsApp."),
    "Einladungslink vom {day}": ("Invite link from {day}", "Lien d’invitation du {day}"),
    "Offene Passwort-Links": ("Open password links", "Liens de mot de passe en attente"),
    "Gilt einmal und {hours} Stunden. Schick den Link nur an die Person, der er gehört.":
        ("Works once and for {hours} hours. Only send the link to the person it belongs to.",
         "Valable une fois et pendant {hours} heures. N’envoie le lien qu’à la personne concernée."),
    "Passwort-Link für {name}": ("Password link for {name}", "Lien de mot de passe pour {name}"),
    "seit {date}": ("since {date}", "depuis le {date}"),
    "bekommt Status-Mails": ("gets status emails", "reçoit les e-mails de statut"),
    "gesperrt": ("blocked", "bloqué"),
    "{n} Auftr.": ("{n} req.", "{n} dem."),
    "Materialkosten aller gedruckten Teile (Schätzung)": ("Material cost of all printed parts (estimate)",
                                                         "Coût matériau de toutes les pièces imprimées (estimation)"),
    "Link für ein neues Passwort erzeugen": ("Create a link for a new password", "Créer un lien pour un nouveau mot de passe"),
    "Passwort-Link": ("Password link", "Lien mot de passe"),
    "Sperren": ("Block", "Bloquer"),
    "Entsperren": ("Unblock", "Débloquer"),
    "Noch niemand dabei. Erzeuge oben einen Einladungslink.": ("Nobody here yet. Create an invite link above.",
                                                              "Personne pour l’instant. Crée un lien d’invitation ci-dessus."),
    "Status-Mails: eingerichtet – Freunde mit E-Mail-Adresse werden bei jeder Statusänderung benachrichtigt.":
        ("Status emails: set up – friends with an email address are notified on every status change.",
         "E-mails de statut : configurés – les amis avec une adresse sont prévenus à chaque changement."),
    "Status-Mails: aus. Trag einen SMTP-Zugang in die .env ein.": ("Status emails: off. Add SMTP settings to the .env.",
                                                                    "E-mails de statut : désactivés. Ajoute un accès SMTP dans le .env."),

    # --- Rechtliches ---
    "Impressum wird geladen …": ("Loading legal notice …", "Chargement des mentions légales …"),
    "Bitte JavaScript aktivieren, um das Impressum zu sehen.": ("Please enable JavaScript to see the legal notice.",
                                                               "Active JavaScript pour voir les mentions légales."),
    "Noch nicht eingetragen.": ("Not filled in yet.", "Pas encore renseigné."),
    "Dieser Text wird von der Werkstatt gepflegt und steht nur in ihrer Sprache zur Verfügung.":
        ("This text is maintained by the workshop and is only available in its language.",
         "Ce texte est rédigé par l’atelier et n’existe que dans sa langue."),
    "Angaben gemäß § 5 DDG": ("Information pursuant to § 5 DDG (German Digital Services Act)",
                              "Informations selon le § 5 DDG (loi allemande sur les services numériques)"),
    "Kontakt": ("Contact", "Contact"),
    "Verantwortlich für den Inhalt": ("Responsible for the content", "Responsable du contenu"),
    "Anschrift wie oben": ("address as above", "adresse ci-dessus"),
    "Privates, nicht-kommerzielles Angebot für einen geschlossenen Freundeskreis.":
        ("Private, non-commercial service for a closed circle of friends.",
         "Service privé et non commercial pour un cercle d’amis fermé."),

    # --- Mails ---
    "Warum?": ("Why?", "Pourquoi ?"),
    "Gewicht (Schätzung)": ("Weight (estimate)", "Poids (estimation)"),
    "Auftrag ansehen": ("View request", "Voir la demande"),
    "Dein Druckwunsch ist eingegangen.": ("Your print request has arrived.", "Ta demande d’impression est bien arrivée."),
    "Dein Druckwunsch ist eingeplant – bald liegt er auf dem Druckbett.":
        ("Your print request is planned – it’ll be on the print bed soon.",
         "Ta demande est planifiée – elle sera bientôt sur le plateau."),
    "Dein Druckwunsch ist fertig gedruckt.": ("Your print is finished.", "Ton impression est terminée."),
    "Die Werkstatt schlägt Abholzeiten vor. Such dir eine aus.":
        ("The workshop suggests pickup times. Pick one.", "L’atelier propose des horaires de retrait. Choisis-en un."),
    "Dein Druck ist abgeholt. Viel Freude damit!": ("Your print has been picked up. Enjoy it!", "Ton impression a été récupérée. Profites-en !"),
    "{name} hat einen Abholtermin gewählt.": ("{name} picked a pickup time.", "{name} a choisi un horaire de retrait."),
    "Bitte zwei bis vier Zeitfenster eintragen.": ("Please enter two to four time windows.", "Indique deux à quatre créneaux."),
    "Das Ende muss nach dem Anfang liegen.": ("The end must be after the start.", "La fin doit être après le début."),
    "Das Datum liegt in der Vergangenheit.": ("That date is in the past.", "Cette date est passée."),
    "Das Datum liegt zu weit in der Zukunft.": ("That date is too far ahead.", "Cette date est trop lointaine."),
    "Bitte ein gültiges Datum und eine Uhrzeit eintragen.": ("Please enter a valid date and time.", "Indique une date et une heure valides."),
    "Jedes Zeitfenster nur einmal.": ("Each time window only once.", "Chaque créneau une seule fois."),
    "Abholung geht nur bei einem Auftrag mit Freund.":
        ("Pickup is only for a request that has a friend.", "Le retrait ne vaut que pour une demande avec un ami."),
    "Zeiten lassen sich jetzt nicht vorschlagen.": ("Times can’t be suggested right now.", "Les horaires ne peuvent pas être proposés maintenant."),
    "Der Freund hat noch keinen Termin gewählt.": ("The friend hasn’t picked a time yet.", "L’ami n’a pas encore choisi d’horaire."),
    "Bitte die Zeiten über das Formular vorschlagen.": ("Please suggest the times with the form.", "Propose les horaires avec le formulaire."),
    "Zeiten vorschlagen": ("Suggest times", "Proposer des horaires"),
    "Abholzeiten": ("Pickup times", "Horaires de retrait"),
    "Abholtermin": ("Pickup time", "Horaire de retrait"),
    "Diesen Termin": ("This time", "Cet horaire"),
    "gewählt": ("chosen", "choisi"),
    "Datum": ("Date", "Date"),
    "Bis": ("To", "À"),
    "Preis aushandeln": ("Negotiate price", "Négocier le prix"),
    "abgemacht": ("agreed", "convenu"),
    "Angebot der Werkstatt": ("Workshop offer", "Offre de l’atelier"),
    "Gegenvorschlag des Freundes": ("Friend’s counteroffer", "Contre-proposition de l’ami"),
    "Der Freund muss annehmen oder einen Gegenvorschlag machen. Bis dahin wird nicht gedruckt.": ("The friend has to accept or make a counteroffer. Nothing is printed until then.", "L’ami doit accepter ou faire une contre-proposition. Rien n’est imprimé d’ici là."),
    "Annehmen": ("Accept", "Accepter"),
    "Bitte eine Zahl eingeben.": ("Please enter a number.", "Saisissez un nombre."),
    "Nächster Schritt": ("Next step", "Étape suivante"),
    "Ablehnen": ("Decline", "Refuser"),
    "Grund": ("Reason", "Motif"),
    "Status frei ändern (Korrektur)": ("Change status freely (correction)", "Changer le statut librement (correction)"),
    "Währung": ("Currency", "Devise"),
    "Aussehen": ("Appearance", "Apparence"),
    "Eigener Name in der Kopfzeile und ein Design für die ganze Seite. Hell und Dunkel gibt es bei jedem Design.": ("Your own name in the header and a design for the whole site. Every design comes in light and dark.", "Votre propre nom dans l’en-tête et un design pour tout le site. Chaque design existe en clair et en sombre."),
    "Name der Werkstatt": ("Workshop name", "Nom de l’atelier"),
    "Design": ("Design", "Design"),
    "Werkstatt: Orange, Datenblatt": ("Workshop: orange, datasheet", "Atelier : orange, fiche technique"),
    "Wald: Grün, weich und rund": ("Forest: green, soft and round", "Forêt : vert, doux et arrondi"),
    "Blueprint: Blau, kantig, Seitenleiste": ("Blueprint: blue, sharp, sidebar", "Blueprint : bleu, anguleux, barre latérale"),
    "Glas: Milchglas, Blau, Segment-Reiter": ("Glass: frosted glass, blue, segmented tabs", "Verre : verre dépoli, bleu, onglets segmentés"),
    "Aurora: Violett, getönte Flächen, Navigationsleiste": ("Aurora: purple, tinted surfaces, navigation bar", "Aurore : violet, surfaces teintées, barre de navigation"),
    "Panel: Seitenmenü, Akzent-Balken, Blau": ("Panel: side menu, accent bar, blue", "Panneau : menu latéral, barre d’accent, bleu"),
    "Terminal: Monospace, Grün, eckig": ("Terminal: monospace, green, square", "Terminal : monospace, vert, angulaire"),
    "Zeitung: Serifen, Linien, Rot": ("Newspaper: serifs, rules, red", "Journal : empattements, filets, rouge"),
    "Pop: dicke Rahmen, harte Schatten, Pink": ("Pop: thick borders, hard shadows, pink", "Pop : bordures épaisses, ombres dures, rose"),
    "Für Preise, Guthaben und Mails. Gespeicherte Auftragsbeträge und manuelle Preise werden nicht umgerechnet. Bambuddy-Preise werden beim nächsten Abgleich neu übernommen.":
        ("For prices, credit and emails. Saved order amounts and manual prices keep their numeric values. Bambuddy prices refresh on the next sync.",
         "Pour les prix, le crédit et les e-mails. Les montants enregistrés et les prix manuels restent identiques. Les prix Bambuddy sont actualisés à la prochaine synchronisation."),
    "Bitte den Preis als Zahl eingeben, z. B. 12,50.": ("Please enter the price as a number, e.g. 12.50.", "Saisissez le prix sous forme de nombre, p. ex. 12,50."),
    "Auf diesen Preis lässt sich gerade nicht antworten. Lade die Seite neu, vielleicht hat sich schon etwas geändert.": ("This price can’t be answered right now. Reload the page, something may have changed.", "Impossible de répondre à ce prix pour le moment. Rechargez la page, quelque chose a peut-être changé."),
    "Bitte den Betrag als Zahl eingeben, z. B. 10 oder -5.": ("Please enter the amount as a number, e.g. 10 or -5.", "Saisissez le montant sous forme de nombre, p. ex. 10 ou -5."),
    "Der Betrag muss zwischen 0,01 und 1000 liegen (mit Minus zum Abziehen).": ("The amount must be between 0.01 and 1000 (use a minus to deduct).", "Le montant doit être compris entre 0,01 et 1000 (avec un moins pour déduire)."),
    "Bitte den Aufschlag als Zahl eingeben, z. B. 20.": ("Please enter the surcharge as a number, e.g. 20.", "Saisissez la majoration sous forme de nombre, p. ex. 20."),
    "Du bist nicht angemeldet, oder die Sitzung ist abgelaufen. Bitte melde dich neu an.": ("You are not signed in, or your session has expired. Please sign in again.", "Vous n’êtes pas connecté, ou votre session a expiré. Reconnectez-vous."),
    "Das hat nicht geklappt": ("That didn’t work", "Ça n’a pas marché"),
    "Das hat nicht geklappt. Bitte prüfe deine Eingabe und versuche es noch einmal.": ("That didn’t work. Please check your input and try again.", "Ça n’a pas marché. Vérifiez votre saisie et réessayez."),
    "Dafür hast du keine Berechtigung.": ("You don’t have permission to do that.", "Vous n’avez pas l’autorisation de faire cela."),
    "Diese Seite oder dieser Auftrag existiert nicht (mehr).": ("This page or order does not exist (any more).", "Cette page ou cette commande n’existe pas (ou plus)."),
    "Diese Aktion ist hier nicht möglich.": ("This action isn’t possible here.", "Cette action n’est pas possible ici."),
    "Das wurde schon erledigt.": ("That has already been done.", "C’est déjà fait."),
    "Es ist ein Fehler aufgetreten. Bitte versuche es noch einmal.": ("Something went wrong. Please try again.", "Une erreur s’est produite. Réessayez."),
    "Ein Serverfehler ist aufgetreten. Protokollreferenz: {reference}": ("A server error occurred. Log reference: {reference}", "Une erreur du serveur s’est produite. Référence du journal : {reference}"),
    "Zurück zur Übersicht": ("Back to overview", "Retour à l’aperçu"),
    "Als abgemacht eintragen": ("Mark as agreed", "Marquer comme convenu"),
    "Zum Beispiel, wenn ihr euch schon mündlich geeinigt habt.": ("For example, if you already agreed verbally.", "Par exemple, si vous êtes déjà d’accord oralement."),
    "Mein Gegenvorschlag": ("My counteroffer", "Ma contre-proposition"),
    "Senden": ("Send", "Envoyer"),
    "Die Werkstatt antwortet. Bis dahin wird nicht gedruckt.": ("The workshop will reply. Nothing is printed until then.", "L’atelier répond. Rien n’est imprimé d’ici là."),
    "Neues Angebot": ("New offer", "Nouvelle offre"),
    "Angebot senden": ("Send offer", "Envoyer l’offre"),
    "Der Freund bekommt eine Mail und antwortet im Auftrag. Gedruckt wird erst, wenn der Preis abgemacht ist.": ("The friend gets an email and replies in the request. Printing starts once the price is agreed.", "L’ami reçoit un e-mail et répond dans la demande. L’impression démarre une fois le prix convenu."),
    "Der Preis ist noch nicht abgemacht.": ("The price hasn’t been agreed yet.", "Le prix n’est pas encore convenu."),
    "Für ein Angebot brauchst du einen Preis.": ("You need a price for an offer.", "Il faut un prix pour une offre."),
    "Angebot der Werkstatt: {price}": ("Workshop offer: {price}", "Offre de l’atelier : {price}"),
    "Preis abgemacht: {price}": ("Price agreed: {price}", "Prix convenu : {price}"),
    "Gegenvorschlag: {price}": ("Counteroffer: {price}", "Contre-proposition : {price}"),
    "Gegenvorschlag": ("Counteroffer", "Contre-proposition"),
    "Limit offener Aufträge": ('Open request limit', 'Limite de demandes ouvertes'),
    "So viele Aufträge darf ein Freund gleichzeitig offen haben (neu oder geplant). Die Werkstatt hat kein Limit.": ('This many requests a friend may have open at once (new or planned). The workshop has no limit.', 'Nombre de demandes qu’un ami peut avoir ouvertes en même temps (nouvelles ou planifiées). L’atelier n’a pas de limite.'),
    "Offene Aufträge pro Freund": ('Open requests per friend', 'Demandes ouvertes par ami'),
    "Sendungsverfolgung": ("Tracking", "Suivi du colis"),
    "Sendungsnummer oder Verfolgungs-Link": ("Tracking number or link", "Numéro ou lien de suivi"),
    "(wird mit „Unterwegs“ per Mail verschickt)": ("(sent by email with “On its way”)", "(envoyé par e-mail avec « En route »)"),
    "Dein Druck ist unterwegs zu dir.": ("Your print is on its way to you.", "Ton impression est en route."),
    "Dein Druck ist angekommen. Viel Freude damit!": ("Your print has arrived. Enjoy!", "Ton impression est arrivée. Bon amusement !"),
    "Dein Druckwunsch kann leider nicht gedruckt werden.": ("Unfortunately your print request can’t be printed.",
                                                            "Ta demande ne peut malheureusement pas être imprimée."),
    "Du bekommst diese Mail, weil du in {shop} eine E-Mail-Adresse hinterlegt hast.":
        ("You’re getting this email because you added an email address in {shop}.",
         "Tu reçois cet e-mail parce que tu as indiqué une adresse dans {shop}."),
    "Keine Mails mehr? Adresse im Profil löschen:": ("No more emails? Remove the address in your profile:",
                                                     "Plus d’e-mails ? Supprime l’adresse dans ton profil :"),
    "Passwort zurücksetzen": ("Reset password", "Réinitialiser le mot de passe"),
    "Dein Link für ein neues Passwort – gilt {hours} Stunden.": ("Your link for a new password – valid for {hours} hours.",
                                                                 "Ton lien pour un nouveau mot de passe – valable {hours} heures."),
    "Du hast einen Link für ein neues Passwort angefordert. Ein Klick genügt – danach bist du direkt angemeldet.":
        ("You asked for a link to set a new password. One click is enough – you’ll be signed in right after.",
         "Tu as demandé un lien pour un nouveau mot de passe. Un clic suffit – tu seras connecté juste après."),
    "Du hast einen Link für ein neues Passwort angefordert:": ("You asked for a link to set a new password:",
                                                               "Tu as demandé un lien pour un nouveau mot de passe :"),
    "Neues Passwort setzen": ("Set new password", "Choisir un nouveau mot de passe"),
    "Der Link gilt {hours} Stunden und nur einmal.": ("The link is valid for {hours} hours and works once.",
                                                     "Le lien est valable {hours} heures et une seule fois."),
    "Du warst das nicht? Dann ignoriere diese Mail einfach – dein Passwort bleibt, wie es ist.":
        ("Wasn’t you? Just ignore this email – your password stays as it is.",
         "Ce n’était pas toi ? Ignore simplement cet e-mail – ton mot de passe ne change pas."),

    # --- Meldungen aus app.py ---
    "Du hast schon {n} offene Aufträge. Warte, bis welche gedruckt sind.":
        ("You already have {n} open requests. Wait until some are printed.",
         "Tu as déjà {n} demandes en cours. Attends que certaines soient imprimées."),
    "Dein Speicherplatz ({mb} MB) ist voll.": ("Your storage ({mb} MB) is full.", "Ton espace de stockage ({mb} Mo) est plein."),
    "Zu viele Fehlversuche. Bitte 15 Minuten warten.": ("Too many failed attempts. Please wait 15 minutes.",
                                                        "Trop d’échecs. Merci d’attendre 15 minutes."),
    "Name oder Passwort falsch.": ("Wrong name or password.", "Nom ou mot de passe incorrect."),
    "Diese Einladung ist ungültig oder abgelaufen.": ("This invitation is invalid or has expired.",
                                                      "Cette invitation est invalide ou a expiré."),
    "Name: 3–30 Zeichen, nur Buchstaben, Ziffern, . _ -": ("Name: 3–30 characters, only letters, digits, . _ -",
                                                           "Nom : 3 à 30 caractères, uniquement lettres, chiffres, . _ -"),
    "Passwort: mindestens 8 Zeichen.": ("Password: at least 8 characters.", "Mot de passe : au moins 8 caractères."),
    "Dieser Name ist schon vergeben.": ("This name is already taken.", "Ce nom est déjà pris."),
    "Bitte entweder einen Link oder eine 3D-Datei angeben.": ("Please provide either a link or a 3D file.",
                                                              "Indique soit un lien, soit un fichier 3D."),
    "Bitte einen Link mit http:// oder https:// eingeben.": ("Please enter a link starting with http:// or https://.",
                                                             "Saisis un lien commençant par http:// ou https://."),
    "Freund": ("Friend", "Ami"),
    "Freund suchen …": ("Search friend …", "Chercher un ami …"),
    "G-code": ("G-code", "G-code"),
    "G-code entfernen": ("Remove G-code", "Retirer le G-code"),
    "Herunterladen": ("Download", "Télécharger"),
    "Hochladen": ("Upload", "Téléverser"),
    "Hinterleg den geslicten G-code (.gcode, bis 100 MB). Er bleibt am Auftrag und lässt sich später an den Drucker senden.":
        ("Store the sliced G-code (.gcode, up to 100 MB). It stays with the request and can be sent to the printer later.",
         "Dépose le G-code tranché (.gcode, 100 Mo max.). Il reste avec la demande et peut être envoyé à l’imprimante plus tard."),
    "G-code-Dateien hinzufügen": ("Add G-code files", "Ajouter des fichiers G-code"),
    "Mehrere Dateien möglich, z. B. eine je Druckplatte. Eine Datei mit gleichem Namen wird ersetzt.":
        ("Several files are possible, e.g. one per build plate. A file with the same name is replaced.",
         "Plusieurs fichiers possibles, par ex. un par plateau. Un fichier du même nom est remplacé."),
    "Andere G-code-Datei": ("Other G-code file", "Autre fichier G-code"),
    "Zuletzt gesendet: {when}": ("Last sent: {when}", "Dernier envoi : {when}"),
    "Gedruckt": ("Printed", "Imprimé"),
    "Gedruckt: {when}": ("Printed: {when}", "Imprimé : {when}"),
    "G-code-Dateien: {done} von {n} gedruckt": ("G-code files: {done} of {n} printed",
                                                "Fichiers G-code : {done} sur {n} imprimés"),
    "So funktioniert's": ("How it works", "Comment ça marche"),
    "Größte Druckgröße: {dims} mm": ("Largest print size: {dims} mm", "Taille d’impression maximale : {dims} mm"),
    "Modelle finden:": ("Find models:", "Trouver des modèles :"),
    "Von der Werkstatt": ("From the workshop", "De la part de l’atelier"),
    "In drei Schritten zum ersten Druck": ("Your first print in three steps", "Ta première impression en trois étapes"),
    "Modell aussuchen": ("Pick a model", "Choisis un modèle"),
    "Link von einer Modellseite kopieren oder eigene Datei nehmen.": ("Copy a link from a model site or use your own file.",
                                                                  "Copie un lien d’un site de modèles ou prends ton fichier."),
    "Wunsch einreichen": ("Submit your request", "Dépose ta demande"),
    "Farbe und Stückzahl wählen, abschicken.": ("Choose colour and quantity, send it.", "Choisis la couleur et la quantité, envoie."),
    "Status verfolgen": ("Follow the status", "Suis le statut"),
    "Du siehst hier, wann dein Druck geplant und fertig ist.": ("Here you see when your print is planned and done.",
                                                              "Tu vois ici quand ton impression est prévue et prête."),
    "Begrüßung und Hilfe": ("Welcome and help", "Accueil et aide"),
    "Alles ist freiwillig. Die Hilfeseite ist ohne Anmeldung lesbar, schreib dort nichts Privates hinein. In eigenen Texten gilt: Leerzeile = neuer Abschnitt, erste Zeile = Überschrift. Adressen mit https:// werden anklickbar, mit eigenem Wort so: [Wort](https://…). Eigene Texte erscheinen nur in der Sprache, in der du sie schreibst.":
        ("Everything is optional. The help page can be read without signing in, so put nothing private there. In your own texts: blank line = new section, first line = heading. Addresses with https:// become links, or use your own word: [word](https://…). Your own texts appear only in the language you write them in.",
         "Tout est facultatif. La page d’aide est lisible sans connexion, n’y mets rien de privé. Dans tes textes : ligne vide = nouvelle section, première ligne = titre. Les adresses en https:// deviennent des liens, ou avec ton propre mot : [mot](https://…). Tes textes n’apparaissent que dans la langue où tu les écris."),
    "Begrüßung auf der Anmeldeseite": ("Welcome on the sign-in page", "Accueil sur la page de connexion"),
    "Leer = keine Begrüßung.": ("Empty = no welcome text.", "Vide = pas de message d’accueil."),
    "Einsteiger-Tipps": ("Tips for beginners", "Conseils pour débuter"),
    "Leer oder unverändert = Standardtext in der Sprache des Besuchers.": ("Empty or unchanged = default text in the visitor’s language.",
                                                                          "Vide ou inchangé = texte par défaut dans la langue du visiteur."),
    "Hausregeln, Kosten, Abholung": ("House rules, costs, pickup", "Règles, coûts, retrait"),
    "FAQ": ("FAQ", "FAQ"),
    "Hausregeln": ("House rules", "Règles"),
    "Der Drucker": ("The printer", "L’imprimante"),
    "Vorrätige Filamente": ("Filaments in stock", "Filaments en stock"),
    "Ich nehme nur, was Material und Strom kosten.": ("I only charge material and power.", "Je ne demande que la matière et le courant."),
    "Abholung": ("Pickup", "Retrait"),
    "Nach Absprache.": ("By arrangement.", "Sur rendez-vous."),
    "Der graue Text ist nur ein Beispiel. Leer = kein Reiter.": ("The grey text is only an example. Empty = no tab.",
                                                                "Le texte gris n’est qu’un exemple. Vide = pas d’onglet."),
    "Freiwillig. Druckgröße und vorrätige Filamente erscheinen dort von selbst.": (
        "Optional. Print size and filaments in stock appear there automatically.",
        "Facultatif. La taille d’impression et les filaments en stock s’affichent automatiquement."),
    "Technische Daten": ("Technical data", "Données techniques"),
    "Düsentemperatur: bis 300 °C": ("Nozzle temperature: up to 300 °C", "Température de buse : jusqu’à 300 °C"),
    "Druckbett: bis 100 °C": ("Print bed: up to 100 °C", "Plateau : jusqu’à 100 °C"),
    "Materialien: PLA, PETG, ABS": ("Materials: PLA, PETG, ABS", "Matières : PLA, PETG, ABS"),
    "Düse: 0,4 mm": ("Nozzle: 0.4 mm", "Buse : 0,4 mm"),
    "Eine Zeile je Eintrag, „Name: Wert“. Daraus wird eine Tabelle. Leer = keine Tabelle.": ("One line per entry, “name: value”. This becomes a table. Empty = no table.", "Une ligne par entrée, « nom : valeur ». Cela devient un tableau. Vide = pas de tableau."),
    "Bereiche der Werkstatt": ("Workshop sections", "Sections de l’atelier"),
    "Allgemein": ("General", "Général"),
    "Preise und Zahlung": ("Prices and payment", "Prix et paiement"),
    "Sicherung": ("Backup", "Sauvegarde"),
    "Höchstens {n} G-code-Dateien je Auftrag.": ("At most {n} G-code files per request.",
                                                 "Au maximum {n} fichiers G-code par demande."),
    "Zuteilen": ("Assign", "Attribuer"),
    "Bitte wählen": ("Please choose", "Veuillez choisir"),
    "Bitte einen Freund auswählen.": ("Please choose a friend.", "Veuillez choisir un ami."),
    "Der Auftrag hat schon einen Auftraggeber.": ("This request already has an owner.", "Cette demande a déjà un demandeur."),
    "Die Werkstatt hat dir diesen Auftrag zugeordnet.": ("The workshop assigned this request to you.", "L’atelier t’a attribué cette demande."),
    "Bitte Filament und Farbe auswählen.": ("Please choose a filament and colour.", "Choisis un filament et une couleur."),
    "Das Modell ({dims} mm) passt nicht in den Druckbereich ({bed} mm).":
        ("The model ({dims} mm) doesn’t fit the build volume ({bed} mm).",
         "Le modèle ({dims} mm) ne tient pas dans le volume d’impression ({bed} mm)."),
    "Nur echte STL-, 3MF- oder STEP-Dateien bis 100 MB.": ("Only real STL, 3MF or STEP files up to 100 MB.",
                                                         "Uniquement de vrais fichiers STL, 3MF ou STEP jusqu’à 100 Mo."),
    "Die Datei ist zu groß (max. 100 MB).": ("The file is too big (max. 100 MB).", "Le fichier est trop gros (max. 100 Mo)."),
    "Nur JPG, PNG, GIF oder WebP bis 5 MB.": ("Only JPG, PNG, GIF or WebP up to 5 MB.", "Uniquement JPG, PNG, GIF ou WebP jusqu’à 5 Mo."),
    "Das sieht nicht wie eine E-Mail-Adresse aus.": ("That doesn’t look like an email address.",
                                                     "Ça ne ressemble pas à une adresse e-mail."),
    "E-Mail-Adresse gelöscht – du bekommst keine Mails mehr.": ("Email address removed – you won’t get any more emails.",
                                                                "Adresse supprimée – tu ne recevras plus d’e-mails."),
    "Reich zuerst einen Auftrag ein – die Testmail zeigt deinen neuesten.":
        ("Send a request first – the test email shows your latest one.",
         "Envoie d’abord une demande – l’e-mail de test affiche la plus récente."),
    "Versand fehlgeschlagen. Die Werkstatt schaut nach.": ("Sending failed. The workshop will take a look.",
                                                           "L’envoi a échoué. L’atelier va regarder."),
    "Testmail an {to} ist raus.": ("Test email sent to {to}.", "E-mail de test envoyé à {to}."),
    "Zu viele Versuche. Bitte 15 Minuten warten.": ("Too many attempts. Please wait 15 minutes.",
                                                    "Trop de tentatives. Merci d’attendre 15 minutes."),
    "Dieser Link ist ungültig oder abgelaufen.": ("This link is invalid or has expired.", "Ce lien est invalide ou a expiré."),
    "Die E-Mail-Adresse im Impressum sieht nicht richtig aus.": ("The email address in the legal notice doesn’t look right.",
                                                                 "L’adresse e-mail des mentions légales semble incorrecte."),

    # --- Hinweis: App auf den Startbildschirm ---
    "Als App auf den Startbildschirm": ("Add as an app to your home screen", "Ajouter l’app à l’écran d’accueil"),
    "Tippe im Browser auf „Teilen“ (eventuell erst auf „…“) und dann auf „Zum Home-Bildschirm“.":
        ("In your browser, tap “Share” (you may need to tap “…” first), then “Add to Home Screen”.",
         "Dans ton navigateur, touche « Partager » (éventuellement d’abord « … »), puis « Sur l’écran d’accueil »."),
    "In der App vom Home-Bildschirm meldest du dich einmal neu an.":
        ("In the app on your home screen you need to sign in once again.",
         "Dans l’app de l’écran d’accueil, connecte-toi une nouvelle fois."),
    "Öffne das Menü deines Browsers (⋮) und tippe auf „App installieren“ oder „Zum Startbildschirm hinzufügen“.":
        ("Open your browser menu (⋮) and tap “Install app” or “Add to Home screen”.",
         "Ouvre le menu de ton navigateur (⋮) et touche « Installer l’application » ou « Ajouter à l’écran d’accueil »."),
    "App installieren": ("Install app", "Installer l’application"),
    "Nicht mehr anzeigen": ("Don’t show again", "Ne plus afficher"),

    # --- JavaScript (Upload-Prüfung, 3D-Ansicht, Impressum) ---
    "✗ Die Dateien sind zusammen größer als 100 MB.": ("✗ Together the files are larger than 100 MB.", "✗ Ensemble, les fichiers dépassent 100 Mo."),
    "{name} wird ausgemessen …": ("Measuring {name} …", "Mesure de {name} …"),
    "Maße: {d} mm": ("Dimensions: {d} mm", "Dimensions : {d} mm"),
    "✓ Maße: {d} mm – passt aufs Druckbett": ("✓ Dimensions: {d} mm – fits the print bed",
                                              "✓ Dimensions : {d} mm – tient sur le plateau"),
    "✗ Maße: {d} mm – zu groß für den Druckbereich ({bed} mm)": ("✗ Dimensions: {d} mm – too big for the build volume ({bed} mm)",
                                                                  "✗ Dimensions : {d} mm – trop grand pour le volume d’impression ({bed} mm)"),
    "Als Werkstatt kannst du trotzdem anlegen.": ("As the workshop you can still create it.",
                                                  "En tant qu’atelier, tu peux quand même la créer."),
    "Bitte verkleinern oder teilen.": ("Please scale it down or split it.", "Réduis-le ou découpe-le."),
    "{n} Dateien": ("{n} files", "{n} fichiers"),
    "3D-Dateien": ("3D files", "Fichiers 3D"),
    "(Häkchen: zählt für den Preis)": ("(ticked: counts towards the price)", "(coché : compte dans le prix)"),
    "Für den Preis zählen: {name}": ("Count towards the price: {name}", "Compter dans le prix : {name}"),
    "Auswahl speichern": ("Save selection", "Enregistrer la sélection"),
    "Datei löschen": ("Delete file", "Supprimer le fichier"),
    "Welche Datei soll geöffnet werden?": ("Which file should be opened?", "Quel fichier ouvrir ?"),
    "Weitere 3D-Dateien hinzufügen": ("Add more 3D files", "Ajouter des fichiers 3D"),
    "Höchstens {n} Dateien pro Auftrag.": ("At most {n} files per request.", "{n} fichiers au maximum par demande."),
    "Die letzte Datei eines Auftrags ohne Link kann nicht gelöscht werden.":
        ("The last file of a request without a link cannot be deleted.",
         "Le dernier fichier d’une demande sans lien ne peut pas être supprimé."),
    "oder klicken zum Auswählen -- auch mehrere, zusammen bis 100 MB":
        ("or click to choose -- several allowed, up to 100 MB in total", "ou clique pour choisir -- plusieurs possibles, 100 Mo au total"),
    "Die Datei konnte nicht gelesen werden. Ist es eine echte STL-, 3MF- oder STEP-Datei?":
        ("The file couldn’t be read. Is it a real STL, 3MF or STEP file?",
         "Impossible de lire le fichier. Est-ce un vrai fichier STL, 3MF ou STEP ?"),
    "Maße: {d} mm (B × T × H)": ("Dimensions: {d} mm (W × D × H)", "Dimensions : {d} mm (L × P × H)"),
    "✓ passt aufs Druckbett": ("✓ fits the print bed", "✓ tient sur le plateau"),
    "✗ größer als Druckbereich ({bed} mm)": ("✗ larger than the build volume ({bed} mm)",
                                            "✗ plus grand que le volume d’impression ({bed} mm)"),
    "✓ Maße: {d} mm – passt gedreht aufs Druckbett (Platzbedarf {f} mm)":
        ("✓ Dimensions: {d} mm – fits the print bed when rotated (footprint {f} mm)",
         "✓ Dimensions : {d} mm – tient sur le plateau une fois tourné (emprise {f} mm)"),
    "⚠ Maße: {d} mm – größer als der Druckbereich, aber jedes Teil passt einzeln. Die Werkstatt prüft das.":
        ("⚠ Dimensions: {d} mm – larger than the build volume, but each part fits on its own. The workshop will check.",
         "⚠ Dimensions : {d} mm – plus grand que le volume d’impression, mais chaque pièce tient seule. L’atelier vérifiera."),
    "Projekt mit {n} Platten:": ("Project with {n} plates:", "Projet avec {n} plateaux :"),
    "Platte {n}": ("Plate {n}", "Plateau {n}"),
    "✓ passt gedreht aufs Druckbett": ("✓ fits the print bed when rotated", "✓ tient sur le plateau une fois tourné"),
    "⚠ passt nur in Teilen – die Werkstatt prüft das": ("⚠ only fits in parts – the workshop will check",
                                                      "⚠ ne tient qu’en plusieurs parties – l’atelier vérifiera"),
    "Modell konnte nicht angezeigt werden.": ("The model couldn’t be displayed.", "Impossible d’afficher le modèle."),

    # --- Einstellungen: Tabs ---
    "Bereiche der Einstellungen": ("Settings sections", "Sections des réglages"),
    "Drucker": ("Printer", "Imprimante"),
    "Benachrichtigungen": ("Notifications", "Notifications"),
    "Vorschau & Slicer": ("Preview & slicer", "Aperçu et trancheur"),
    "Filamente": ("Filaments", "Filaments"),

    # --- Archiv ---
    "Archiv": ("Archive", "Archives"),
    "Werkstatt -- Archiv": ("Workshop -- Archive", "Atelier -- Archives"),
    "Archivieren": ("Archive", "Archiver"),
    "Zurückholen": ("Restore", "Restaurer"),
    "Ausgewählte archivieren": ("Archive selected", "Archiver la sélection"),
    "Ausgewählte zurückholen": ("Restore selected", "Restaurer la sélection"),
    "Auftrag {nr} auswählen": ("Select request {nr}", "Sélectionner la demande {nr}"),
    "Archiviert am {at}": ("Archived on {at}", "Archivée le {at}"),
    "Eingereicht ab": ("Submitted from", "Envoyée à partir du"),
    "Eingereicht bis": ("Submitted until", "Envoyée jusqu’au"),
    "Das Archiv ist leer": ("The archive is empty", "Les archives sont vides"),
    "Gedruckte und abgelehnte Aufträge landen hier nach der Frist aus den Einstellungen oder per Knopf.":
        ("Printed and declined requests end up here after the period set in Settings, or with a button.",
         "Les demandes imprimées ou refusées arrivent ici après le délai fixé dans les réglages, ou avec un bouton."),
    "Gedruckte und abgelehnte Aufträge verschwinden nach so vielen Tagen aus der Warteschlange und liegen im Archiv, mit Suche. 0 = nie automatisch, nur per Knopf.":
        ("Printed and declined requests leave the queue after this many days and move to the searchable archive. "
         "0 = never automatically, only with the button.",
         "Les demandes imprimées ou refusées quittent la file après ce nombre de jours et vont dans les archives, "
         "avec recherche. 0 = jamais automatiquement, seulement avec le bouton."),
    "Archivieren nach": ("Archive after", "Archiver après"),
    "Tagen": ("days", "jours"),

    # --- Slicer ---
    "Slicer": ("Slicer", "Trancheur"),
    "Link-Vorschau (optional)": ("Link preview (optional)", "Aperçu des liens (facultatif)"),
    "Manche Seiten sperren den automatischen Abruf von Titel und Bild. Mit eigenem Zugang geht es trotzdem: Thingiverse-App-Token (thingiverse.com/developers) und Cults3D-Nickname mit API-Schlüssel aus deinem Cults-Konto. Die Werte werden verschlüsselt gespeichert und nie wieder angezeigt. Ein leeres Feld lässt den gespeicherten Wert unverändert.":
        ("Some sites block automatic fetching of title and image. With your own access it still works: Thingiverse app token (thingiverse.com/developers) and Cults3D nickname with the API key from your Cults account. Values are stored encrypted and never shown again. An empty field keeps the stored value.",
         "Certains sites bloquent la récupération automatique du titre et de l’image. Avec ton propre accès, ça marche quand même : jeton d’appli Thingiverse (thingiverse.com/developers) et pseudo Cults3D avec la clé API de ton compte Cults. Les valeurs sont chiffrées et jamais réaffichées. Un champ vide conserve la valeur enregistrée."),
    "Thingiverse: App-Token": ("Thingiverse: app token", "Thingiverse : jeton d’appli"),
    "Cults3D: Nickname": ("Cults3D: nickname", "Cults3D : pseudo"),
    "Cults3D: API-Schlüssel": ("Cults3D: API key", "Cults3D : clé API"),
    "(in der .env gesetzt, dort ändern)": ("(set in .env, change it there)", "(défini dans .env, à modifier là-bas)"),
    "✓ gesetzt": ("✓ set", "✓ défini"),
    "nicht lesbar, bitte neu eingeben": ("unreadable, please enter again", "illisible, saisis à nouveau"),
    "Entfernen": ("Remove", "Supprimer"),
    "In {name} öffnen": ("Open in {name}", "Ouvrir dans {name}"),
    "Knöpfe im Auftrag, die die 3D-Datei direkt in deinem Slicer am PC öffnen. Der Slicer muss installiert sein. Der Link gilt eine Stunde.":
        ("Buttons on a request that open the 3D file directly in the slicer on your computer. The slicer must be "
         "installed. The link is valid for one hour.",
         "Des boutons sur la demande qui ouvrent le fichier 3D directement dans le trancheur de ton ordinateur. Le "
         "trancheur doit être installé. Le lien est valable une heure."),

    # --- Trinkgeld ---
    "Trinkgeld": ("Tip", "Pourboire"),
    "Trinkgeld geben": ("Leave a tip", "Laisser un pourboire"),
    "Trinkgeld-Link": ("Tip link", "Lien pour le pourboire"),
    "Freiwillig: Dein Link zu PayPal.me, Ko-fi oder Ähnlichem. Freunde sehen dann einen Knopf im Profil und bei gedruckten Aufträgen. Die App verarbeitet kein Geld. Leer = kein Knopf.":
        ("Optional: your link to PayPal.me, Ko-fi or similar. Friends then see a button in their profile and on "
         "printed requests. The app itself handles no money. Empty = no button.",
         "Facultatif : ton lien PayPal.me, Ko-fi ou similaire. Tes amis voient alors un bouton dans leur profil et "
         "sur les demandes imprimées. L’app ne gère aucun argent. Vide = pas de bouton."),
    "Bitte eine vollständige Adresse mit https:// eintragen, z. B. https://paypal.me/deinname.":
        ("Please enter a full address starting with https://, e.g. https://paypal.me/yourname.",
         "Saisis une adresse complète commençant par https://, p. ex. https://paypal.me/tonnom."),

    # --- Statistik ---
    "Statistik": ("Statistics", "Statistiques"),
    "Werkstatt -- Statistik": ("Workshop -- Statistics", "Atelier -- Statistiques"),
    "Deine Statistik": ("Your statistics", "Tes statistiques"),
    "Gedruckte Teile": ("Printed parts", "Pièces imprimées"),
    "Material": ("Material", "Matière"),
    "Materialkosten": ("Material cost", "Coût de la matière"),
    "Kosten": ("Cost", "Coût"),
    "Ø Wartezeit": ("Avg. waiting time", "Attente moyenne"),
    "{n} Tage": ("{n} days", "{n} jours"),
    "Lieblings-Filament": ("Favourite filament", "Filament préféré"),
    "Monat": ("Month", "Mois"),
    "Nach Monaten": ("By month", "Par mois"),
    "Total {year}": ("Total {year}", "Total {year}"),
    "Eingereicht zählt nach Datum des Auftrags, Gedruckt nach Datum des Drucks. Material und Kosten sind grob aus dem Modellvolumen geschätzt.":
        ("Submitted counts by request date, Printed by print date. Material and cost are rough estimates from the "
         "model volume.",
         "Envoyée compte selon la date de la demande, Imprimée selon la date d’impression. Matière et coût sont "
         "estimés grossièrement à partir du volume du modèle."),
    "Nach Status": ("By status", "Par statut"),
    "Beliebteste Filamente": ("Most popular filaments", "Filaments les plus demandés"),
    "Beliebteste Farben": ("Most popular colours", "Couleurs les plus demandées"),
    "Ablehnungsgründe": ("Reasons for declining", "Motifs de refus"),
    "ohne Grund": ("no reason given", "sans motif"),
    "Noch keine Daten.": ("No data yet.", "Pas encore de données."),
    "Noch nichts abgelehnt.": ("Nothing declined yet.", "Rien de refusé pour l’instant."),
    "Noch keine Zahlen": ("No numbers yet", "Pas encore de chiffres"),
    "Sobald Aufträge eingehen, siehst du hier, was los ist.":
        ("As soon as requests come in, you’ll see what’s going on here.",
         "Dès que des demandes arrivent, tu verras ici ce qui se passe."),
    # --- Vorab zahlen (Haken pro Auftrag oder Guthaben-Konto) ---
    "Vorab zahlen": ("Pay in advance", "Payer d'avance"),
    "Vorab bezahlen": ("Pay in advance", "Payer d'avance"),
    "Vorab zahlen: an": ("Pay in advance: on", "Payer d'avance : oui"),
    "Vorab zahlen: aus": ("Pay in advance: off", "Payer d'avance : non"),
    "Optional: Freunde zahlen die Filament-Kosten vor dem Druck. Die App rechnet nur und merkt sich den Stand – das Geld läuft außerhalb (bar, PayPal …). Eingeschaltet wird es danach pro Freund auf der Freunde-Seite.":
        ("Optional: friends pay the filament cost before printing. The app only calculates and remembers the status – the money changes hands outside it (cash, PayPal …). It is then switched on per friend on the Friends page.",
         "Facultatif : les amis paient le filament avant l'impression. L'application ne fait que calculer et retenir l'état – l'argent passe en dehors (espèces, PayPal …). On l'active ensuite pour chaque ami sur la page Amis."),
    "Aus": ("Off", "Désactivé"),
    "Pro Auftrag bezahlen": ("Pay per request", "Payer par demande"),
    "(Freund sieht den Preis, du setzt den Haken „bezahlt“)":
        ("(friend sees the price, you tick “paid”)", "(l'ami voit le prix, tu coches « payé »)"),
    "Guthaben-Konto": ("Credit account", "Compte crédit"),
    "(du lädst Guthaben auf, Aufträge werden davon bezahlt)":
        ("(you top up credit, requests are paid from it)", "(tu recharges le crédit, les demandes en sont payées)"),
    "Aufschlag für Strom, Verschleiß und Ausschuss": ("Surcharge for power, wear and failed prints",
                                                       "Supplément pour électricité, usure et échecs"),
    "Richtwert 30 %. Preis = Filamentkosten × (1 + Aufschlag). Die Filamentkosten kommen aus dem Preis pro kg unter „Filamente“. Ohne Volumen oder Preis pro kg legst du den Preis am Auftrag selbst fest.":
        ("Rule of thumb 30 %. Price = filament cost × (1 + surcharge). The filament cost comes from the price per kg under “Filaments”. Without volume or price per kg you set the price on the request yourself.",
         "Valeur indicative 30 %. Prix = coût du filament × (1 + supplément). Le coût du filament vient du prix au kg sous « Filaments ». Sans volume ni prix au kg, tu fixes le prix sur la demande."),
    "Guthaben": ("Credit", "Crédit"),
    "Dein Guthaben": ("Your credit", "Ton crédit"),
    "Aufladen": ("Top up", "Recharger"),
    "Betrag in Euro": ("Amount in euros", "Montant en euros"),
    "Aufladen lässt du es bei der Werkstatt. Jeder Auftrag wird davon bezahlt, abgelehnte bekommst du zurück.":
        ("You top it up at the workshop. Every request is paid from it; rejected ones are refunded.",
         "Tu le fais recharger à l'atelier. Chaque demande en est payée ; les refusées sont remboursées."),
    "Aufladung": ("Top-up", "Recharge"),
    "Korrektur": ("Correction", "Correction"),
    "Rückerstattung": ("Refund", "Remboursement"),
    "bezahlt": ("paid", "payé"),
    "offen": ("open", "en attente"),
    "kostenlos": ("free", "gratuit"),
    "€ offen": ("€ open", "€ en attente"),
    "Preis festlegen": ("Set price", "Fixer le prix"),
    "automatisch": ("automatic", "automatique"),
    "Leer = automatisch aus Filamentkosten und Aufschlag. 0 = kostenlos.":
        ("Empty = automatic from filament cost and surcharge. 0 = free.",
         "Vide = automatique d'après le coût du filament et le supplément. 0 = gratuit."),
    "Als bezahlt markieren": ("Mark as paid", "Marquer comme payé"),
    "Haken zurücknehmen": ("Undo tick", "Annuler la coche"),
    "Der Preis steht noch nicht fest. Die Werkstatt legt ihn fest.":
        ("The price is not set yet. The workshop will set it.", "Le prix n'est pas encore fixé. L'atelier le fixera."),
    "Bitte zahl den Betrag an die Werkstatt, bevor gedruckt wird. Sie setzt den Haken, sobald er angekommen ist.":
        ("Please pay the amount to the workshop before printing. It ticks the box once the money has arrived.",
         "Merci de payer le montant à l'atelier avant l'impression. Il coche la case dès que l'argent est arrivé."),
    "Der Preis wird von deinem Guthaben abgebucht, sobald die Werkstatt den Auftrag annimmt ({balance} da). Reicht es nicht, lass es bei der Werkstatt aufladen.":
        ("The price is deducted from your credit once the workshop accepts the order ({balance} available). If it is not enough, have it topped up at the workshop.",
         "Le prix est déduit de ton crédit dès que l'atelier accepte la demande ({balance} disponible). S'il ne suffit pas, fais-le recharger à l'atelier."),
    "Wird abgebucht, sobald du den Auftrag annimmst (Status „geplant“) und das Guthaben reicht ({balance} da).":
        ("Charged as soon as you accept the order (status “planned”) and the credit is enough ({balance} available).",
         "Débité dès que tu acceptes la demande (statut « planifié ») et que le crédit suffit ({balance} disponible)."),
    "Du zahlst vorab: Der Preis wird von deinem Guthaben abgebucht, sobald die Werkstatt den Auftrag annimmt. Dein Guthaben: {balance}.":
        ("You pay in advance: the price is deducted from your credit once the workshop accepts the order. Your credit: {balance}.",
         "Tu paies d'avance : le prix est déduit de ton crédit dès que l'atelier accepte la demande. Ton crédit : {balance}."),
    "Schätzung als Preis übernehmen ({price})":
        ("Use estimate as price ({price})", "Reprendre l'estimation comme prix ({price})"),
    "Du zahlst vorab: Nach dem Einreichen siehst du den Preis. Gedruckt wird, sobald die Werkstatt die Zahlung bestätigt hat.":
        ("You pay in advance: after submitting you will see the price. Printing starts once the workshop has confirmed the payment.",
         "Tu paies d'avance : après l'envoi tu vois le prix. L'impression commence dès que l'atelier a confirmé le paiement."),
    "Noch nicht bezahlt: Erst die Zahlung bestätigen, das Guthaben aufladen oder einen Preis festlegen.":
        ("Not paid yet: first confirm the payment, top up the credit or set a price.",
         "Pas encore payé : confirme d'abord le paiement, recharge le crédit ou fixe un prix."),
    "Schon bezahlt: Der Preis lässt sich nicht mehr ändern.":
        ("Already paid: the price can no longer be changed.", "Déjà payé : le prix ne peut plus être modifié."),
    "Erst einen Preis festlegen.": ("Set a price first.", "Fixe d'abord un prix."),
    "Das Guthaben kann nicht unter 0 fallen.": ("The credit cannot drop below 0.", "Le crédit ne peut pas passer sous 0."),
}

# Texte, die static/*.js braucht; base.html legt sie für die gewählte Sprache als JSON in die Seite
JS_KEYS = (
    "Push auf diesem Gerät einschalten", "Push auf diesem Gerät ausschalten",
    "Push geht nur über HTTPS und in einem Browser mit Push-Unterstützung. Auf dem iPhone: die App zuerst zum Home-Bildschirm hinzufügen (ab iOS 16.4).",
    "Meldungen sind im Browser blockiert. Erlaube sie in den Einstellungen für diese Seite.",
    "Das hat nicht geklappt. Bitte noch einmal versuchen.",
    "✗ Die Dateien sind zusammen größer als 100 MB.", "{name} wird ausgemessen …", "Maße: {d} mm",
    "✓ Maße: {d} mm – passt aufs Druckbett", "✗ Maße: {d} mm – zu groß für den Druckbereich ({bed} mm)",
    "Als Werkstatt kannst du trotzdem anlegen.", "Bitte verkleinern oder teilen.",
    "Die Datei konnte nicht gelesen werden. Ist es eine echte STL-, 3MF- oder STEP-Datei?", "Maße: {d} mm (B × T × H)",
    "✓ passt aufs Druckbett", "✗ größer als Druckbereich ({bed} mm)", "Modell konnte nicht angezeigt werden.",
    "✓ Maße: {d} mm – passt gedreht aufs Druckbett (Platzbedarf {f} mm)",
    "⚠ Maße: {d} mm – größer als der Druckbereich, aber jedes Teil passt einzeln. Die Werkstatt prüft das.",
    "Projekt mit {n} Platten:", "Platte {n}", "✓ passt gedreht aufs Druckbett", "⚠ passt nur in Teilen – die Werkstatt prüft das",
    "E-Mail", "Angaben gemäß § 5 DDG", "Kontakt", "Telefon", "Verantwortlich für den Inhalt", "Anschrift wie oben",
    "Privates, nicht-kommerzielles Angebot für einen geschlossenen Freundeskreis.",
)

# Datenschutz-Vorlage für die Einstellungen; "de" setzt app.py (DATENSCHUTZ_TEMPLATE)
PRIVACY_TEMPLATES = {
    "en": """Controller
The person named in the legal notice.

What is stored
– Account: name, password (as a hash only), optional email address and language
– Requests: links, uploaded 3D files, preview images, chosen filament
– One sign-in cookie and one language cookie (technically necessary), no tracking or advertising cookies
– The server briefly logs IP addresses to protect against attacks

Why
Only to accept and work through print requests and – if wanted – to send status updates by email. No sharing with third parties, no analytics, no external fonts or scripts.

Where
On a private server. Status emails are sent through the workshop's email provider.

Your rights
Access, correction and deletion of your data: a short message to the workshop is enough. You can delete your email address yourself in your profile at any time.""",
    "fr": """Responsable
La personne indiquée dans les mentions légales.

Ce qui est enregistré
– Compte : nom, mot de passe (uniquement sous forme de hash), adresse e-mail et langue facultatives
– Demandes : liens, fichiers 3D envoyés, images d'aperçu, filament choisi
– Un cookie de connexion et un cookie de langue (techniquement nécessaires), aucun cookie de suivi ou publicitaire
– Le serveur enregistre brièvement les adresses IP pour se protéger des attaques

Pourquoi
Uniquement pour recevoir et traiter les demandes d'impression et – si tu le souhaites – t'informer du statut par e-mail. Aucune transmission à des tiers, aucun outil d'analyse, aucune police ni script externe.

Où
Sur un serveur privé. Les e-mails de statut passent par le fournisseur e-mail de l'atelier.

Tes droits
Accès, rectification et suppression de tes données : un petit message à l'atelier suffit. Tu peux supprimer toi-même ton adresse e-mail dans ton profil à tout moment.""",
}

PRIVACY_EXTRA = {
    "de": {
        "ntfy": """Meldungen über ntfy
Trägst du in deinem Profil ein ntfy-Thema ein, schickt die Werkstatt Meldungen zu deinen Aufträgen (Auftragsnummer, Titel, Nachrichten der Werkstatt, Link) an den ntfy-Server {server}. Abweichend von „keine Weitergabe an Dritte“ liegen sie dort und gehen an alle, die das Thema abonnieren. Das Thema dient als Passwort. Für den Server gelten zusätzlich die Datenschutzregeln seines Betreibers. Das Thema kannst du jederzeit im Profil löschen.""",
        "ntfy_own": """Meldungen an die Werkstatt
Die Werkstatt bekommt Meldungen zu neuen Aufträgen und Rückfragen (mit deinem Namen, dem Titel und einem Link) per ntfy auf ihr Handy. Dafür nutzt sie einen ntfy-Server, für den die Datenschutzregeln seines Betreibers gelten.""",
        "apprise": """Meldungen über Apprise
Trägst du in deinem Profil eine Apprise-Adresse ein (z. B. für Telegram, Discord oder Slack), schickt die Werkstatt Meldungen zu deinen Aufträgen (Auftragsnummer, Titel, Nachrichten der Werkstatt, Link) an den Dienst, den diese Adresse nennt. Abweichend von „keine Weitergabe an Dritte“ erfährt dieser Dienst damit davon, und seine Datenschutzregeln gelten zusätzlich. Die Adresse wird nie wieder angezeigt und lässt sich jederzeit im Profil entfernen.""",
        "push": """Meldungen per Push im Browser
Schaltest du in deinem Profil Push für ein Gerät ein, schickt die Werkstatt Meldungen zu deinen Aufträgen (Auftragsnummer, Titel, Nachrichten der Werkstatt, Link) verschlüsselt über den Push-Dienst deines Browsers (Google, Mozilla, Apple oder Microsoft). Abweichend von „keine Weitergabe an Dritte“ läuft die verschlüsselte Nachricht damit über dessen Server, und seine Datenschutzregeln gelten zusätzlich. Gespeichert wird nur die Geräteadresse des Push-Dienstes samt Schlüsseln. Du kannst Push im Profil jederzeit ausschalten, dann wird sie gelöscht.""",
    },
    "en": {
        "ntfy": """Notifications through ntfy
If you enter an ntfy topic in your profile, the workshop sends notifications about your requests (request number, title, messages from the workshop, link) to the ntfy server {server}. Contrary to "no sharing with third parties", they are stored there and reach everyone who subscribes to the topic. The topic works as a password. The server operator's privacy rules apply as well. You can delete the topic in your profile at any time.""",
        "ntfy_own": """Notifications to the workshop
The workshop receives notifications about new requests and questions (with your name, the title and a link) on its phone through ntfy. It uses an ntfy server for this, and its operator's privacy rules apply.""",
        "apprise": """Notifications through Apprise
If you enter an Apprise address in your profile (e.g. for Telegram, Discord or Slack), the workshop sends notifications about your requests (request number, title, messages from the workshop, link) to the service named in that address. Contrary to "no sharing with third parties", that service learns of them, and its privacy rules apply as well. The address is never shown again and can be removed in your profile at any time.""",
        "push": """Notifications by browser push
If you turn on push for a device in your profile, the workshop sends notifications about your requests (request number, title, messages from the workshop, link), encrypted, through the push service of your browser (Google, Mozilla, Apple or Microsoft). Contrary to "no sharing with third parties", the encrypted message passes through that provider's servers, and its privacy rules apply as well. Only the push service's device address and keys are stored. You can turn push off in your profile at any time, which deletes them.""",
    },
    "fr": {
        "ntfy": """Notifications via ntfy
Si tu saisis un sujet ntfy dans ton profil, l'atelier envoie des notifications sur tes demandes (numéro, titre, messages de l'atelier, lien) au serveur ntfy {server}. Contrairement à « aucune transmission à des tiers », elles y sont stockées et parviennent à toute personne abonnée au sujet. Le sujet sert de mot de passe. Les règles de confidentialité de l'exploitant du serveur s'appliquent aussi. Tu peux supprimer le sujet dans ton profil à tout moment.""",
        "ntfy_own": """Notifications pour l'atelier
L'atelier reçoit sur son téléphone, via ntfy, des notifications sur les nouvelles demandes et questions (avec ton nom, le titre et un lien). Il utilise pour cela un serveur ntfy dont l'exploitant a ses propres règles de confidentialité.""",
        "apprise": """Notifications via Apprise
Si tu saisis une adresse Apprise dans ton profil (p. ex. pour Telegram, Discord ou Slack), l'atelier envoie des notifications sur tes demandes (numéro, titre, messages de l'atelier, lien) au service indiqué par cette adresse. Contrairement à « aucune transmission à des tiers », ce service en a connaissance, et ses règles de confidentialité s'appliquent aussi. L'adresse n'est plus jamais affichée et peut être retirée de ton profil à tout moment.""",
        "push": """Notifications push dans le navigateur
Si tu actives le push pour un appareil dans ton profil, l'atelier envoie des notifications sur tes demandes (numéro, titre, messages de l'atelier, lien), chiffrées, via le service push de ton navigateur (Google, Mozilla, Apple ou Microsoft). Contrairement à « aucune transmission à des tiers », le message chiffré transite par les serveurs de ce fournisseur, et ses règles de confidentialité s'appliquent aussi. Seuls l'adresse d'appareil du service push et les clés sont stockées. Tu peux désactiver le push dans ton profil à tout moment, ce qui les supprime.""",
    },
}

# Standardtext der Seite „So funktioniert's“; die Werkstatt kann ihn in den Einstellungen ersetzen.
# Leerzeile = neuer Abschnitt, erste Zeile = Überschrift.
HELP_TEMPLATES = {
    "de": """In drei Schritten zum Druck
1. Such dir ein Modell aus oder lade deine eigene Datei hoch.
2. Reich deinen Wunsch ein, mit Farbe und Stückzahl.
3. Verfolge den Status. Ist der Druck fertig, holst du ihn ab.

Wo finde ich Modelle?
Auf Seiten wie Printables, MakerWorld oder Thingiverse. Kopier einfach den Link in deinen Auftrag. Selbst entworfene Teile lädst du als STL-, 3MF- oder STEP-Datei hoch; zum Einsteigen eignet sich Tinkercad.

Worauf sollte ich achten?
Schau dir die Größe an und ob andere das Modell schon erfolgreich gedruckt haben. Weit überhängende Teile brauchen Stützen, das kostet Material und Nacharbeit. Beachte die Lizenz des Modells.

PLA oder PETG?
PLA passt für Deko und alles in der Wohnung. PETG ist zäher und verträgt mehr Wärme, gut für draußen oder belastete Teile. Bist du unsicher, schreib kurz dazu, wofür das Teil gedacht ist.

Gut zu wissen
3D-Drucke sind nicht lebensmittelecht. Ein Druck dauert oft mehrere Stunden, hab also etwas Geduld.

Welche Dateien kann ich hochladen?
STL, 3MF und STEP. STL ist am weitesten verbreitet. 3MF merkt sich zusätzlich Farben und mehrere Teile.

Kann ich eigene Modelle entwerfen?
Ja. Mit Tinkercad geht das im Browser und ohne Vorkenntnisse; für genauere Teile gibt es Onshape oder FreeCAD. Speichere dein Teil als STL, 3MF oder STEP.

Geht auch mehrfarbig?
Oft ja, wenn der Drucker das kann. Am besten als 3MF mit zugewiesenen Farben. Jeder Farbwechsel kostet Zeit und Material.

Was bedeuten die Status?
Eingereicht: dein Wunsch ist angekommen. Geplant: er steht auf der Liste. Gedruckt: fertig. Bei Versand folgen Unterwegs und Zugestellt. Abgelehnt: den Grund siehst du am Auftrag.

Wie lange dauert es?
Das hängt von der Größe des Teils und der Warteschlange ab. Den Stand siehst du jederzeit in deinem Auftrag.""",
    "en": """Three steps to your print
1. Pick a model or upload your own file.
2. Submit your request with colour and quantity.
3. Follow the status. When the print is done, you collect it.

Where do I find models?
On sites like Printables, MakerWorld or Thingiverse. Just paste the link into your request. Parts you designed yourself go up as STL, 3MF or STEP files; Tinkercad is an easy way to start.

What should I look out for?
Check the size and whether others have printed the model successfully. Large overhangs need supports, which costs material and clean-up. Respect the model's licence.

PLA or PETG?
PLA is fine for decoration and anything indoors. PETG is tougher and takes more heat, good for outdoors or parts under load. If you are unsure, add a note saying what the part is for.

Good to know
3D prints are not food safe. A print often takes several hours, so please be patient.

Which files can I upload?
STL, 3MF and STEP. STL is the most common. 3MF also remembers colours and several parts.

Can I design my own models?
Yes. Tinkercad runs in the browser and needs no experience; for precise parts there are Onshape or FreeCAD. Save your part as STL, 3MF or STEP.

Is multi-colour possible?
Often, if the printer supports it. Best as a 3MF with colours assigned. Every colour change costs time and material.

What do the statuses mean?
Submitted: your request has arrived. Planned: it is on the list. Printed: done. With shipping, On its way and Delivered follow. Declined: the reason is shown on the request.

How long does it take?
That depends on the size of the part and the queue. You can see the current state in your request at any time.""",
    "fr": """Trois étapes jusqu'à l'impression
1. Choisis un modèle ou envoie ton propre fichier.
2. Dépose ta demande avec la couleur et la quantité.
3. Suis le statut. Quand l'impression est prête, tu viens la chercher.

Où trouver des modèles ?
Sur des sites comme Printables, MakerWorld ou Thingiverse. Colle simplement le lien dans ta demande. Les pièces que tu as dessinées s'envoient en STL, 3MF ou STEP ; Tinkercad est idéal pour débuter.

À quoi faire attention ?
Regarde la taille et si d'autres ont déjà réussi à imprimer le modèle. Les grands surplombs demandent des supports : plus de matière et de finition. Respecte la licence du modèle.

PLA ou PETG ?
Le PLA convient à la décoration et à l'intérieur. Le PETG est plus résistant et supporte mieux la chaleur, bien pour l'extérieur ou les pièces sollicitées. En cas de doute, indique à quoi servira la pièce.

Bon à savoir
Les impressions 3D ne sont pas alimentaires. Une impression prend souvent plusieurs heures, merci pour ta patience.

Quels fichiers puis-je envoyer ?
STL, 3MF et STEP. Le STL est le plus répandu. Le 3MF garde aussi les couleurs et plusieurs pièces.

Puis-je dessiner mes propres modèles ?
Oui. Tinkercad fonctionne dans le navigateur, sans expérience ; pour des pièces précises, il y a Onshape ou FreeCAD. Enregistre ta pièce en STL, 3MF ou STEP.

Le multicolore est-il possible ?
Souvent, si l'imprimante le permet. De préférence en 3MF avec les couleurs attribuées. Chaque changement de couleur coûte du temps et de la matière.

Que signifient les statuts ?
Envoyée : ta demande est arrivée. Planifiée : elle est sur la liste. Imprimée : c'est prêt. En cas d'envoi suivent En route et Livrée. Refusée : la raison est indiquée sur la demande.

Combien de temps ça prend ?
Cela dépend de la taille de la pièce et de la file d'attente. Tu vois l'état à tout moment dans ta demande.""",
}


def help_template(lang):
    return HELP_TEMPLATES.get(lang, HELP_TEMPLATES["de"])


_COL = {"en": 0, "fr": 1}


def t(lang, text, /, **kw):
    """Text in der Sprache lang; Platzhalter wie {name} werden mit kw gefüllt."""
    row = T.get(text)
    out = row[_COL[lang]] if row and lang in _COL else text
    return out.format(**kw) if kw else out


def js_texts(lang):
    return {k: t(lang, k) for k in JS_KEYS} if lang in _COL else {}
