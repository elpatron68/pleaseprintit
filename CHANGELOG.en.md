# Changelog

🇩🇪 [Deutsche Version](CHANGELOG.md)

All notable changes to PleasePrintit. Versions follow [Semantic Versioning](https://semver.org/), the prebuilt image is available at `ghcr.io/neodk2004/pleaseprintit`.

## [Unreleased]

### Added
- **Pickup:** After “Printed”, the workshop can suggest two to four pickup times instead of shipping. The friend picks one, and the workshop then marks the request as picked up.
- **Pickup and interface (API):** The webhook also reports “Pickup” and “Picked up”. The API can no longer set back an order that is in pickup.
- **Screenshots when installing:** Chrome now shows a richer install dialog with pictures of the queue and a request, two each for desktop and phone (with demo data).

### Changed
- **Browser push:** Our own implementation is replaced by the one from upstream 1.19.0. Devices that are already signed up and the sender key are carried over on first start, so push does not need to be switched on again.
- **Larger preview image:** Hovering over a preview image in the request list shows it large and uncropped next to it.

### Fixed
- **App manifest:** Chrome no longer warns about the icons. Each icon is listed separately as a regular and as a maskable icon, and the manifest now has a fixed app id. The installed app no longer starts with an orange title bar but in the theme's base color.

## [1.23.0] – 2026-12-31

### Added

- **Configuration from an injected file:** set `PLEASEPRINTIT_ENV_FILE` to load dotenv-style configuration from a mounted file, useful for Swarm, Kubernetes and similar deployments. Explicit environment variables take precedence. Thanks to @mikesir87 (#44, #45).

## [1.22.0] – 2026-12-29

### Added
- **Printer maintenance:** a new workshop page with tasks per printer and an interval in days, split into overdue, coming up and done, with progress bars, notes and a history. The app reports due tasks once by e-mail, ntfy or push (from 8 a.m., can be switched off per task). Templates with guide values for 38 printer models, filter by printer, delete by press and hold.

## [1.21.1] – 2026-12-23

### Added
- **Interface (API) with tokens:** programs such as a script at the printer can set an order to “Planned” or “Printed” with `POST /api/v1/orders/{id}/status` (or by G-code file name) and report the **measured consumption** per filament and color in grams. The friend then sees **Cost (measured)** instead of the estimate, already in the status message. The workshop creates tokens with permissions under Settings → Preview & slicer; only a fingerprint is stored, the token is shown once and can be revoked. It works only in the `Authorization: Bearer …` header, never as a sign-in for the web interface, and the price and payment rules apply here too. A reference for developers is in [docs/API.en.md](docs/API.en.md).
- **Read orders (API):** the new permission `orders:read` lets `GET /api/v1/orders` (with filter and paging) and `GET /api/v1/orders/{id}` return the queue, so a script at the printer knows what is next. Email addresses, the internal note and payments are never included.
- **"Printing" and "failed" (API):** besides "planned" and "printed", a printer can report `druckt` and `fehlgeschlagen` (with a reason). This is only a print state on the order: the status stays "planned", friend and workshop see it in the order, and the workshop gets a notification for a failed print.
- **Failed prints count as consumption without being charged:** consumption reported with `fehlgeschlagen` costs the friend nothing but shows up for the workshop in the order and in the statistics ("Failed prints"). `GET /api/v1/usage` returns all measured consumption for programs that keep track of filament.
- **Webhook:** under Settings → Preview & slicer the workshop enters an address, e.g. for a home automation. The app reports new orders, status changes, print state and comments there, signed with a secret. If delivery fails, it keeps trying for about 22 hours, also after a restart. With a test message and a list of the latest deliveries.
- **Create orders (API):** with `orders:create`, `POST /api/v1/orders` creates an order by link, for a friend or the workshop. Without a link it becomes a placeholder to which the workshop attaches the file later. Filament, color and the friend's limit are checked as in the form.
- The reference for developers ([docs/API.en.md](docs/API.en.md)) covers everything new.

### Fixed
- **Update from 1.20.0:** anyone who had installed the briefly published 1.20.0 got an error on the start page after updating to 1.21.0 ("no such column: failed"). The missing columns in the usage table are now added at startup; existing data is kept.

## [1.19.1] – 2026-12-22

Idea and first implementation by ckaczor (PR #42), thank you!

### Added
- **Note for the workshop:** Friends can add an optional note when submitting a request and change it later from the request details, also after a rejection. The workshop can edit it too. Every change is kept in a history showing who changed it, when, and what it said before; the other side is notified. The note and its history carry over when a request is resubmitted, and the note when it is repeated.

## [1.19.0] – 2026-12-18

Idea by elpatron68 (push notifications straight in the app), thank you!

### Added
- **Browser push (Web Push):** friends switch on push for a device in their profile and receive status changes and messages from the workshop as notifications, without an extra app and without an account with any service. The workshop switches it on under Settings → Notifications and receives new print requests, comments and counter-offers, with its own pause switch. A friend’s pause and notification level apply to push as well.
- It needs no new dependency and no setup: encryption (RFC 8291) and sender identification (VAPID) use `cryptography`, the key is created automatically and stored encrypted in the database. Messages go only to the push services of Google, Mozilla, Apple and Microsoft.
- Requirement: HTTPS (`PUBLIC_URL`). On iPhone and iPad (iOS 16.4 or later) the app must first be added to the home screen.
- The privacy page adds a paragraph as soon as a friend uses push.

### Fixed
- The redirect after sign-in now explicitly rejects addresses that contain a host (additional safeguard, the earlier check already worked).

## [1.18.2] – 2026-12-16

Contributions by elpatron68 (preview image, cache, log), thank you!

### Changed
- **G-code files in the log:** When the workshop deletes or replaces a G-code file, the container log (`docker compose logs app`) records the request, file name and time.

### Fixed
- **Replace preview image:** If a request already has a photo of the finished print, the workshop can now replace it together with the preview image (checkbox, ticked by default). Until now the request kept showing the old photo.
- **Replace preview image:** A newly uploaded preview image shows up right away instead of the browser keeping the old one from its cache.
- **Up to date right after updates:** CSS and scripts carry their version in the address, so browsers and the installed app show the new look right after an update instead of the old one from the cache.

### Security
Please update. Reported and fixed by bucketphobia, thank you!
- The protection against other sites submitting forms now covers every form, including before and right after sign-in.
- Sign-in, invitation, "Forgot password?" and password confirmation count failed attempts separately.
- Stored file references cannot delete or move anything outside the data folders. Line breaks in file names and in the ntfy token no longer cause trouble.
- New invitation and password codes have eight characters; open five-character codes stay valid.
- A new password link invalidates older ones. A password reset signs out other devices.
- OpenID Connect sessions with group mapping last 24 hours.
- **Password mails are only sent when `PUBLIC_URL` is set.** Without it, the workshop creates the link under Friends.

After the update, a form opened earlier reports "page is stale" once. Scripts that sign in without a token no longer work.

## [1.18.1] – 2026-12-15

### Added
- **OpenID Connect sign-in (optional):** e.g. with Authentik, ported from the Farm edition. Without `OIDC_ISSUER` nothing changes. Includes OIDC-only sign-in, accounts without invitation, automatic redirect and roles from groups. The settings were contributed by bucketphobia, thank you!

### Changed
- The search field in the request list is marked up as a search area.

### Fixed
- Invalid input no longer causes server errors: non-finite numbers in settings and credit, oversized or non-ASCII ids and quantities, dates with non-ASCII digits, malformed request and settings links, damaged 3MF files and malformed slot or G-code tool ids. Very large ids in addresses show the not-found page.
- A server error now shows a log reference that matches the entry in the log.
- Parallel G-code uploads cannot exceed the per-request limit, and rejected files are removed.
- A manual G-code untick is kept when the camera reports a finished print at the same time.
- Request page: the live picture, the photo of the finished print and the time-lapse reserve their space before they load, and the time-lapse shows a preview picture.
- Profile: saving your notifications works again after sending a test message.

### Security
- Additional browser protection headers (COOP, CORP, Permissions-Policy), and signing out clears the browser cache for this site.
- The error handling, write locks and polish come from contributions by bucketphobia to the Farm edition, thank you!

### Update note
- The image ships three new Python packages (Authlib, joserfc, Requests). If you build yourself: `docker compose up -d --build`.
- The health check in `compose.yaml` now calls `/?autologin=0`. You only need this if you use `OIDC_AUTOLOGIN`.

## [1.17.2] – 2026-12-13

### Added
- **“How it works”:** A help page for beginners, readable without signing in, with the tabs FAQ, House rules and The printer (your own text, a table of technical data, largest print size, filaments in stock). All texts can be edited under **Settings → Workshop**, and addresses become links. The idea comes from elpatron68’s onboarding site, thank you!
- **Start card and welcome:** New friends see three steps to their first print. The workshop can show its own welcome text on the sign-in page.
- **G-code “printed”:** Each file can be ticked off as printed. When the printer reports “complete” through Moonraker, this happens by itself.
- **Demo mode (`DEMO=1`):** for a public showcase. Requests can be viewed and worked on; settings, mail, links and new accounts are locked.

### Changed
- **G-code list:** compact and collapsible, each file on its own by its title. The slot selection stays readable with several tools. Thanks to elpatron68 for the suggestion and the template.
- **G-code “printed”:** The tick is now visible in front of each file, even while the row is collapsed.
- **Settings:** “Workshop” has a second row of tabs: General, Welcome and help, Prices and payment, Backup.
- **Separators:** “--” instead of the middle dot in headings, texts and e-mails.
- **“Glas” design:** real frosted glass with saturated, translucent surfaces over a wave graphic, light and dark.
- **Usability:** the second row of tabs reads as a sub level, the design picker shows tiles with a colour sample, secondary buttons no longer look disabled.

### Fixed
- **Terminal, Wald, Blueprint:** clipped menu items, filters and labels.
- **Zeitung:** figures sit on one baseline.
- **Aurora:** larger navigation icons, matching radius on the file type label.
- **Panel:** logo, name and workshop badge centred.
- The leading zero next to headings is gone.

## [1.16.0] – 2026-12-11

### Added
- **Several G-code files per request:** The workshop stores any number of sliced G-code files with a request (e.g. one per build plate, up to 20), downloads them, replaces one by uploading a file with the same name, or removes them one by one. Each file is sent to the printer on its own and remembers its own CFS spool assignment.
- **Privacy page adapts:** If the workshop uses ntfy (for friends or for itself) or a friend has entered an Apprise address, the privacy page automatically appends a matching paragraph to your own text (German, English, French). A hint appears where it is entered in the profile and in the settings, and the profile text “What is stored” now also names the ntfy topic and the Apprise address.

### Changed
- **Statistics:** Empty months are gone. Earlier years appear as one “Total 2025” row, the current year by month. This also applies on the profile.
- **Interface polish:** On the request page “Next step” sits above the 3D files, only “Accept” is bright orange and secondary actions are muted. Small headings use normal case, the radio buttons in the profile line up, the sign-in page has a wider headline, and the “no notifications” hint is a single line that no longer shows on the profile.
- **Dependencies:** `apprise` 2.4.0 and `cryptography` 51.0.1 (Dependabot, #36 and #37), checked with `pip-audit`.
- **Size check on upload:** Models that only fit the print bed when rotated are no longer rejected. 3MF projects from the slicer (Bambu Studio, OrcaSlicer) with several plates are checked plate by plate instead of as one big block. If the whole thing doesn’t fit but each part does on its own, there is only a notice and the workshop decides.

### Fixed

## [1.15.0] – 2026-12-09

### Added
- **Notifications for friends (idea by elpatron68, #32):** In their profile each friend sets up how we can reach them: by **email**, via **ntfy** (a topic on the server the workshop enters under Settings → Notifications) or via **Apprise** (Telegram, Discord, Slack, Pushover, Pushbullet). All of it is optional. A friend without any way sees a notice on every page that they have to check the order for its status themselves, and the workshop sees them marked “not notified” in the friends list.
- **Notification levels:** Each friend chooses when to be notified: on every status change (default, as before), only when an order is finished or rejected, or no status notifications. Messages, offers and assignments from the workshop always arrive. The level and the pause apply to every way.
- **Apprise with safeguards:** Only services with a fixed target server are allowed, addresses with “?” options are rejected, and the address is never shown again after saving. With ntfy the friend only enters a topic; the server is always the workshop’s. Nobody can point the app at devices on your home network.
- **Store G-code with an order:** upload, download, replace and remove; later it can be sent to the printer without a new file. The tools (colours) are read once on upload so the CFS mapping is right for multicolour G-code too.

### Changed
- **Assigning** is its own row under “From”, with a name search.
- **Statistics:** Long colour names are shortened and show the full name as a tooltip.
- **New dependency:** `apprise` (version 2.3.0), checked with `pip-audit`.

## [1.14.2] – 2026-12-07

Combines all releases of this day (1.14.0 to 1.14.2).

### Added
- **Edit and delete your own requests:** While a request is “new”, the friend can change the title, quantity and filament, or delete it along with its files. The workshop gets notified. Once the workshop has named a price, only deleting is possible; paid requests cannot be deleted.
- **Creality K2 via Moonraker (optional):** Under Settings → Printer you enter the printer address (port 4408 on the K2). The queue shows whether it is reachable and what is printing. On an accepted request you send the G-code sliced in Creality Print to the printer and start it. The request status stays “planned”.
- **CFS slot when starting:** When sending you choose the slot (1A–1D) or the spool holder, one slot per colour. The mapping applies to that print only and is preselected the next time you send.
- **Picture and timelapse from the printer:** With go2rtc’s JPEG address set, the app saves a still as soon as the printer reports the sent job finished, and fetches the timelapse as MP4. The person who ordered sees both on the request; the still is attached to the “Printed” mail. While that file is printing, there is a live view.
- **MakerWorld preview (experimental, optional):** Under Settings → Connections → Link preview the app can fetch title and image through MakerWorld’s model API, also for requests already submitted without an image. Off by default. MakerWorld’s terms of service do not allow automated fetching; the choice is yours.
- **Spoolman: custom materials and multi-colour:** Materials such as “PLA Basic” or “PETG Matte” are taken over with their name and density from Spoolman instead of being skipped. Multi-colour filaments show their first colour.
- **Spoolman: choose the price per kg:** highest spool price, average, lowest, or don’t take over; lower prices only if you turn it on.
- **Assign a workshop request to a friend:** a request you created yourself can be handed to an active friend once, under “From” on the request. They see it among their requests and get an e-mail. In credit mode a “planned” or finished request is charged right away if the balance is enough; otherwise it stays open.

### Changed
- **Printer address check** without a regular expression (code scanning hint).
- **Spoolman remembers the filament ID:** Renaming in Spoolman renames the colour instead of adding a second one. Colours whose filament disappears from Spoolman entirely are hidden from friends. Colours you added by hand stay as they are.

### Fixed
- **Models placed at an angle:** The size check rotated the bounding box instead of the vertices. A part that fits on the bed diagonally in the slicer was therefore treated as too big. The check now measures the vertices. Thanks to elpatron68 for finding and fixing this (#31)!

### Contributions
- Creality K2 (#27) and the MakerWorld preview (#28) are by elpatron68, as are the idea for editing and deleting (#25) and the plan for assigning requests (#26), thank you! The Spoolman improvements build on the thorough test by maume86 (#29), thank you!

## [1.13.0] – 2026-12-06

Combines all releases of this day (1.12.0 to 1.13.0).

### Added
- **Order cost estimates:** Settings → Workshop lets you display material costs alone or include the workshop surcharge. Full estimates can use a simple surcharge or itemized filament, electricity, labor, and upkeep with an estimated print time, which can be overridden per order. The display applies to the list, the order page and status emails.
- **Use estimate as price:** On an order, the workshop can turn the displayed estimate into the fixed price with one click (only when “Pay in advance” is on).
- **Spoolman: schedule for the import:** Under Settings → Filaments you can set an interval in minutes (0 = off), like for Bambuddy. The schedule only applies after one manual import; a new address starts over.
- **Bambuddy filament sync:** Under Settings → Filaments, sync on demand or set an interval in minutes (0 disables the schedule). Each material uses the highest or median spool price per kg, with highest as the default. Sync preserves manually entered prices.
- **Bambuddy currency conversion:** Imported prices are automatically converted using Frankfurter reference rates when the two apps use different currencies.
- **Bambuddy stock:** Sync removes exhausted, archived or missing imported colours from the available choices, restores them when stock returns, and marks low stock in Settings and the order form using Bambuddy’s thresholds. Deleted colours and materials stay excluded until added back manually. Sync still updates colours if Bambuddy settings cannot be read.

### Changed
- **Credit is charged when you accept the order:** In credit mode the app deducts the price when the workshop sets the order to “Planned”, not when it is submitted. The workshop can set a price or make an offer first.

### Security
- **CSRF protection:** Every form of a signed-in user now carries a session token, including the preview upload. Other sites can no longer submit anything on your behalf. Reload open pages once after updating.

### Contribution
- The Bambuddy sync (#23) and the cost estimates (#24) come from bucketphobia, thanks!

## [1.11.3] – 2026-12-05

Combines all releases of this day (1.10.0 to 1.11.3).

### Added
- **Several 3D files per request:** for friends when submitting and for the workshop on the request (up to 20, up to 100 MB per upload in total). Each file is checked against the build volume, the preview can be switched, checkboxes decide which files count towards the price, and “Open in slicer” asks which file.
- **App on the home screen:** on phones and tablets the app explains after sign-in how to add it; where the browser offers it, with an install button. The hint can be dismissed.
- **System backup in the web interface:** Under Settings → Workshop you download database and images and restore them by upload after a reinstall (admin password required, upload up to 100 MB). 3D files are not included.
- **3D files on their own drive (optional):** `compose.models.yaml` with `MODELS_PATH` in `.env`.
- **Spoolman (optional, experimental):** import materials, colours, stock and prices with one button. Friends no longer see used-up colours; a price is only replaced if Spoolman is higher or none was set.
- **Saudi riyal:** Select SAR under Settings → Workshop → Currency. Contributed by bucketphobia (#22), thanks!

### Changed
- A new upload on a request no longer replaces the existing file; it is added.
- Back up before updating (including 3D files): existing requests are moved into the new file list on first start.

### Fixed
- **Security – open redirect after sign-in:** a crafted link could lead to a foreign site after login (tab character in the `next` parameter). Please update.
- The 1.9.0 entry saying MakerWorld is no longer fetched did not apply to the published version and has been removed. The app still tries to fetch it; MakerWorld blocks this, then the domain is shown as title. You can enter title and image yourself.

## [1.9.0] – 2026-12-04

### Added
- **Import filaments from Bambuddy (optional, experimental):** Under Settings → Connections, enter the address and API key of your Bambuddy (the “Read Status” permission is enough). The “Import from Bambuddy” button under Filaments adds missing types and colours; nothing is changed or deleted. Not yet tested against a real Bambuddy, feedback welcome. Idea by bucketphobia (#21), thanks!
- **Several requests at once:** A slow link preview no longer holds up everyone else (gunicorn with 8 threads). Changes are still saved one after another, so that for example an invite cannot be redeemed twice. If you start gunicorn yourself: use only one worker process.
- **Manual** ([docs/MANUAL.md](docs/MANUAL.md), also in [German](docs/HANDBUCH.md)): installation, first steps, inviting friends, everyday use in the workshop, FAQ and troubleshooting for common installation problems, each with screenshots (demo data). The README images were retaken, and the English README shows them with the English interface.

### Fixed
- `.env.example`: the `PUBLIC_URL` and `COMPOSE_FILE` lines meant for a different server were active in the template. Copying it unchanged caused a Compose error (missing `compose.server.yaml`) and wrong invite links. Both lines are now commented out, `PUBLIC_URL` with a neutral example address.

## [1.8.0] – 2026-11-28

### Added
- **Your own look:** Under Settings → Workshop → Appearance you give your workshop its **own name** (up to 40 characters, shown in the header, browser tab and sign-in page) and pick one of nine **designs**, each with its own layout and in light and dark: **Workshop** (orange, as before), **Forest** (green, serif headings, soft corners), **Blueprint** (blue, sharp-edged, sidebar), **Glass** (frosted-glass bar, segmented tabs), **Aurora** (purple, tinted surfaces, navigation bar, at the bottom on phones), **Panel** (side menu with accent bar), **Terminal** (monospace, green, square), **Newspaper** (serifs, masthead, rules) and **Pop** (thick borders, hard shadows). Pure CSS, no new dependency.

- **Emails in your workshop’s look:** Status emails, emails about questions and the password email carry the **workshop name** in the header, in the footer (“You’re getting this email because you added an email address in *name*.”) and as the **sender name**. They also pick up the accent colour, font, corner radius and a logo in the colour of the chosen design. The **plain-text version** of every email contains the name and the footer too. Without a name of your own the emails look as before.

### Fixed
- **Order page with little room:** The right-hand column could grow to the edge of the screen, for example next to a sidebar. The columns now keep to their space.

## [1.7.2] – 2026-11-28

### Added
- **Change the title afterwards:** Each order has a new “Change title” card (friends on their own orders, the workshop on all of them). Handy when the preview does not work, e.g. with MakerWorld. Idea from maume86 (#17), thanks!
- **Image from the clipboard:** A copied image can be pasted straight in with Ctrl+V, on a new order and under “Replace preview image”. No need to save the image as a file first. The server checks type and size (up to 5 MB) as before.
- **GitHub link in the footer:** The workshop sees a short way to the project on GitHub at the bottom. Friends do not see it.

### Changed
- “Change title” and “Replace preview image” now sit right below the order details, so no more scrolling.

## [1.7.1] – 2026-11-27

### Changed
- **Tidier settings:** The long “Workshop” tab is split into three: “Workshop” (archive, currency, limit, pay in advance, tip), “Notifications” (mail, ntfy) and “Preview & slicer”. Saving returns to the right tab.

## [1.7.0] – 2026-11-27

### Added
- **Push notifications via ntfy:** The workshop can get a push notification on their phone for new print requests and questions, via ntfy.sh or a self-hosted ntfy server (home network works too). Set it up under Settings → Workshop → Push notification via ntfy: topic address, optional access token or user:password (stored encrypted, `NTFY_TOKEN` in `.env` takes precedence), a button for a test message, can be paused. Works without e-mail as well. No new dependency. Idea and groundwork by GhostService (PR #18), thank you!

## [1.6.2] – 2026-11-24

### Added
- **Preview for Thingiverse and Cults3D:** With your own free access (Thingiverse app token, Cults3D nickname with API key), the app gets title and image through their official APIs. Without access nothing changes. A short guide is in the README.
- **Access in the settings:** Under Settings → Workshop → Link preview you enter the access directly in the web interface, no Docker knowledge needed. It is stored **encrypted** (derived from `SECRET_KEY`) and never shown again. Variables in `.env` (`THINGIVERSE_TOKEN`, `CULTS3D_USER`, `CULTS3D_KEY`) still take precedence. New dependency: `cryptography`.

## [1.6.1] – 2026-11-24

### Fixed
- **Preview for Printables links:** Printables blocks fetching its web pages. Title and image now come through its API, so the preview works again.
- **MakerWorld:** The site still blocks automatic fetching. When submitting you can now **upload your own image** (collapsible under the link); the title comes from the title field. Automatic fetching will follow as soon as it becomes possible.

### Changed
- **Small images as WebP:** Preview images are scaled down to at most 800 pixels and stored as WebP (instead of originals of several MB). New dependency: Pillow.
- The fetcher identifies itself with its own honest name (`PleasePrintit-LinkPreview`).
- Code tidy-up (number inputs, money display).

## [1.6.0] – 2026-11-22

### Added
- **Selectable currency:** In Settings → Workshop you choose the currency (EUR, USD, GBP, CHF, CAD, AUD, SEK, NOK, DKK, PLN, CZK). Euro still shows “€”, all others show their code, e.g. “USD 12.50”. Nothing is converted.
- **Tidier status area:** The workshop now only sees the **next step** (Accept → Printed → On its way → Delivered). The tracking field only appears when it’s needed. “Decline” can be expanded. The free choice of all statuses is still there as “Change status freely (correction)”.

Thanks to @dexxfm for both ideas.

## [1.5.1] – 2026-11-22

### Fixed
- **Clear error messages:** Errors now show as a regular app page with a readable text and a button back to the overview, instead of a bare “Bad Request”. This includes invalid numbers for price, credit and surcharge, and an expired session.
- **Negotiating a price:** If the friend hasn’t answered an offer (or has no email), the workshop can now move on: **“Mark as agreed”** records a verbal agreement. Before, the order got stuck at “The price hasn’t been agreed yet”.

## [1.5.0] – 2026-11-22

### New
- **Shipping:** After “Printed” there are two new steps, **On its way** and **Delivered**, with a status email to the friend. When you set “On its way” you can enter a **tracking number or tracking link**. It appears in the email and on the request, and a link becomes clickable. Pick-ups keep the existing steps only.
- **Negotiate the price:** The workshop sends an offer, the friend accepts or makes a counteroffer, and the workshop accepts it or sends a new offer. Until the price is agreed, nothing is planned, printed or charged. Both sides get an email.
- **Adjustable open-request limit:** In Settings → Workshop you set how many requests a friend may have open at once. The default is now **50** instead of 10.
- **Status emails in the new design:** The progress bar in the emails now shows hexagons with the filament thread, like in the app, including the shipping steps.

Thanks to @dexxfm for the ideas on shipping and price negotiation.

## [1.4.0] – 2026-11-21

### Added
- **Pay in advance (optional):** under Settings → Workshop choose the mode: off, **tick per request** or **credit account**. It is switched on per friend on the Friends page. The price is filament cost plus a percentage surcharge (default 30 %) for power, wear and failed prints; without volume or price per kg you set it on the request yourself.
  - Without payment a request cannot be set to “planned”.
  - With credit the app deducts when a request is submitted as soon as the balance is enough, and refunds rejected requests. Friends see balance and history on their profile.
  - The money changes hands outside the app (cash, PayPal); it only calculates and remembers the status.
- **New progress bar:** hexagons with a filament thread that gets thicker from step to step. The steps appear one after another with an animation.
- **Animated icons:** all icons move when you hover buttons, links and tabs. With “reduce motion” set in the system everything stays still.

### Security
- For STEP files the volume comes from the friend's browser. The price is never calculated from it; the workshop sets it.

## [1.3.0] – 2026-11-17

### Added
- **E-mail to the workshop on new requests:** enter your address under Settings → Workshop. Empty = no e-mails.
- **Questions on a request:** friend and workshop write to each other right on the request, and the other side gets an e-mail. No more “which size?” in the group chat.
- **Internal note:** a text field on each request that only the workshop sees, e.g. for print settings.
- **Position in the queue:** friends see “Position 3 in the queue”. Planned requests count before new ones.
- **Print again:** printed requests can be ordered again with one click. File, image and filament are copied.
- **Photo of the finished print:** the workshop uploads a photo. The friend sees it on the request and gets it attached to the “Printed” e-mail.
- **Pause e-mails:** friends (profile) and the workshop (settings) can turn e-mails off without deleting their address.

### Fixed
- gunicorn 27 logged `Control server error: Read-only file system` on startup. The unused control socket is now disabled (`--no-control-socket`).

### Security
- gunicorn 26.2.0 → 27.0.0 (stricter HTTP request validation).

## [1.2.0] – 2026-11-09

### Added
- **“Open in slicer”:** buttons on a request open the 3D file directly in OrcaSlicer, Bambu Studio or Creality Print on your computer. Pick which buttons appear under Settings → Workshop. The slicer fetches the file via a signed link that is valid for one hour.

## [1.1.0] – 2026-11-07

### Added
- **Archive with search:** printed and rejected requests move to the archive after a configurable period (default 14 days, 0 = button only) or with a button, several at once. Search by title, file, friend and date range. Friends don't notice any of this.
- **Statistics:** requests, grams and material cost per month, popular filaments and colors, waiting time and rejection reasons for you. Every friend sees their own numbers on their profile.
- **Tip button:** your own link (PayPal.me, Ko-fi …) shows up on printed requests. The app itself handles no money.
- **STEP files** from CAD programs with 3D preview, dimensions and volume, read right in the browser.

### Changed
- Settings split into four tabs: printer, filaments, workshop, legal.
- New filaments are picked from a fixed list of 14 types with the density pre-filled, instead of free text.

### Fixed
- Rejected requests with a reason could not be opened in the workshop view (error 500).

### Security
- The STEP reader (occt-import-js 0.0.23, LGPL-2.1) runs isolated in a Web Worker. Only there is `eval` allowed, all pages stay without it.

## [1.0.0] – 2026-11-07

First self-hosting release.

### Features
- **Requests by link or file:** a link to Printables, MakerWorld or Thingiverse (title and preview image are fetched) or your own STL or 3MF file.
- **3D preview in the browser** with dimensions and a check whether the model fits your build plate.
- **Filaments and colors** from your stock, or “Random”. Add a price per kg to get a material cost estimate.
- **“Printed for you”:** parts, weight and material cost per friend on their profile and in the friends list.
- **Clear status:** submitted → planned → printed, or rejected with a reason. Optional e-mail notifications.
- **Invite only:** invite links are valid for 7 days and can be used once. Accounts can be disabled, “forgot password” works via e-mail.
- **Fair limits:** at most 10 open requests and 500 MB of 3D files per person.
- **German, English, French** for the whole app, e-mails always in the recipient's language.
- **Mobile friendly:** installable on the home screen (PWA), light and dark theme.
- **Legal notice and privacy page** built in, unreadable for address scrapers.
- **Runs almost anywhere:** prebuilt image for x86 and ARM64 (including Raspberry Pi 4/5), SQLite instead of a database server, about 50 MB of RAM.
- **Daily backups** with a verification tool, the last 14 are kept.
- **Secure by default:** SSRF protection when fetching previews, CSP and HSTS headers, brute-force throttling on logins, container without extra privileges and with a read-only file system.

### Project
- Install with Docker Compose or Dockhand, instructions in German and English.
- Tests, compose validation and a Docker test run via GitHub Actions, Dependabot for dependencies.
- MIT license, `SECURITY.md`, issue templates and `AGENTS.md`.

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
