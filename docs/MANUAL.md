# PleasePrintit – Manual

**English** · [Deutsch](HANDBUCH.md)

For everyone who runs PleasePrintit themselves: install it, invite friends, work through the requests, and what to do when something gets stuck.
For the short version and the feature overview, see the [README](../README.en.md).

**Contents:** [1. Installation](#1-installation) · [2. First steps](#2-first-steps-as-admin) · [3. Inviting friends](#3-inviting-friends) · [4. Everyday use](#4-everyday-use-in-the-workshop) · [5. FAQ](#5-faq) · [6. Troubleshooting](#6-troubleshooting)

---

## 1. Installation

You need **Docker with Compose** on a machine that is running whenever your friends should be able to submit something (PC, NAS, Raspberry Pi 4/5 with a 64-bit system). The prebuilt image is available for x86 and ARM64.

```sh
mkdir pleaseprintit && cd pleaseprintit
curl -fsSLO https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/compose.yaml
curl -fsSL -o .env https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/.env.example
nano .env                           # change ADMIN_PASSWORD and SECRET_KEY
mkdir -p data backups
sudo chown 1000:1000 data backups   # Linux only: the app runs as user 1000 inside the container
docker compose up -d
```

The app then runs at `http://<your-machine>:8080`. Sign in with the name **admin** and your `ADMIN_PASSWORD`.

| Setting in `.env` | Required | Meaning |
|---|---|---|
| `ADMIN_PASSWORD` | yes | Password of the `admin` account |
| `SECRET_KEY` | yes | Long random string; protects sessions and stored credentials. **Do not change it later** |
| `PORT` | no | Default `8080` |
| `PUBLIC_URL` | no | Only behind an HTTPS proxy, e.g. `https://print.example.com`. Used for invite links |
| `SMTP_…` | no | For status emails (see [6.6](#66-no-emails-arrive)) |

**Quick random string:** `openssl rand -base64 36`

**With Git instead of the prebuilt image, or with Dockhand:** see [README → Getting started](../README.en.md#getting-started) and [Alternative: with Dockhand](../README.en.md#alternative-with-dockhand).

**Making it reachable from the internet:** put the app behind a reverse proxy with HTTPS (Nginx Proxy Manager, Caddy, Traefik) and set the address as `PUBLIC_URL`. The proxy must let uploads of up to 100 MB through (Nginx: `client_max_body_size 110m;`).

**Update:** `docker compose pull && docker compose up -d`. Your data in `./data` is kept.

## 2. First steps as admin

1. **Settings → Workshop:** your workshop's name, design, currency and the house rules (German, English, French). **Settings → Printer:** your print bed (for the “does it fit?” check).
2. **Add your filaments:** what you have in stock, with colours and price per kg. Friends choose from these; without a price there is no cost estimate.
3. **Fill in the legal notice** if the app is reachable from the internet.
4. Optional: status emails and push notifications (**Settings → Notifications**), previews for Thingiverse and Cults3D (**Preview & slicer**), slicer buttons.

<p align="center"><img src="settings-filaments.en.png" alt="Settings, Filaments tab: PETG, PLA and TPU with price per kg, density and colours" width="80%"></p>

*Settings → Filaments: price per kg, density and the colours your friends can choose from.*

<p align="center"><img src="settings-workshop.en.png" alt="Settings, Workshop tab: archive, appearance with workshop name and nine designs, currency, open request limit, pay in advance, tip" width="80%"></p>

*Settings → Workshop: archive period, name and design of your workshop, currency, open request limit, pay in advance and tip.*

## 3. Inviting friends

1. Under **Friends**, click **Create invite link** and send the link through your chat app.

<p align="center"><img src="friends.en.png" alt="Friends page with one open invitation and three friends" width="80%"></p>

2. The link is valid for **7 days and works once**. Your friend reads the house rules, ticks them off, and picks a name (3–30 characters) and a password (at least 8 characters).

<p align="center"><img src="invite.en.png" alt="Welcome page for friends with fields for name and password" width="80%"></p>

3. A template for the message to your friends:

> Hi! I run a small print workshop. Open this link, pick a name and a password, and submit your print wishes there: `<link>`. Tap *New request*, paste the link to the model (or upload an STL/3MF/STEP file), choose filament and quantity. You can follow the status in the app. Under *Profile* you can add an email address, then you get a message when something changes.

**Growing the group step by step:** There is no fixed upper limit for friends. Start with three to five, collect feedback for a week, then invite more in batches. By default each friend may have **50 open requests** and **500 MB** of 3D files (the number of open requests can be changed in the settings). Under **Friends** you can block someone at any time.

**App on the home screen.** On phones and tablets a hint appears after sign-in explaining how, with an **Install app** button if the browser offers it (HTTPS only). If the browser offers no button: **Share** → **Add to Home Screen**, then sign in once again in that app. **Don't show again** hides the hint on this device.

## 4. Everyday use in the workshop

**How a friend submits a request.** Under **New request** they paste a link or drag one or more STL, 3MF or STEP files into the box, choose filament and colour (“Random” means you pick) and the quantity. Every file is measured; if one doesn't fit on the print bed, the app says so right away.

<p align="center"><img src="new-request.en.png" alt="New request form: link or file, filament and colour, quantity and title" width="60%"></p>

After that the friend sees their requests with status and, if you have set prices, the price.

<p align="center"><img src="my-requests.en.png" alt="My requests list as seen by a friend, one request Planned, one Printed" width="80%"></p>

**The queue.** All open requests with preview image, filament, weight and material cost. Filter and search at the top.

<p align="center"><img src="auftraege.en.png" alt="The workshop's request list with status, filament, weight and material cost" width="80%"></p>

**One request.** Rotatable 3D preview, dimensions and the check whether the model fits on the print bed. The status runs **Submitted → Planned → Printed** (optionally on through *On its way* to *Delivered*, with a tracking number) or **Declined** with a reason. One click opens the file in your slicer.

**Several files in one request** (up to 20, up to 100 MB per upload in total), for example for multi-part models:

- Clicking a file name shows that part in the 3D preview.
- Use the checkboxes to choose which files count towards the price, then **Save selection**. One piece is one set of all ticked files. Prices already charged or fixed don't change.
- The slicer buttons ask which file to open. Each file can be downloaded or deleted on its own.
- Under **Add more 3D files** you add files later, also to a link. To replace one, delete the old file. For parts that are too big, the workshop only gets a notice.

<p align="center"><img src="auftrag-3d.en.png" alt="Request with rotatable 3D preview, progress and cost estimate in dark mode" width="80%"></p>

**Questions.** You and your friend write to each other right on the request, and the other side gets an email. There is also an **internal note** that only you can see. Everything about a request stays together instead of being scattered across chats.

<p align="center"><img src="rueckfragen.en.png" alt="Request as a friend sees it, with queue position and questions to the workshop" width="80%"></p>

**Photo and “Print again”.** After printing you can upload a photo. It goes out with the “Printed” email. Your friend can order the same thing again with one click.

<p align="center"><img src="foto-nochmal.en.png" alt="Printed request with a photo of the finished print and a Print again button in dark mode" width="80%"></p>

**Archive and statistics.** Finished requests move to the (searchable) archive after a period you can set. Statistics show requests, grams and cost per month.

**Backups.** A backup is created daily in `./backups`; the last 14 are kept.
- Back up now: `docker compose run --rm backup python backup.py --once`
- Check: `docker compose run --rm backup python backup.py --check /backups/<file>.tar.gz`
- Restore: `docker compose stop app`, unpack the archive into `./data`, `docker compose start app`.
- **In the web interface** (Settings → Workshop → System backup): download or upload database and images, up to 100 MB, without 3D files. After a reinstall, sign in with the admin password and upload the file. Friends have to sign in again afterwards. With a new `SECRET_KEY`, enter stored API keys again.
- **3D files on their own drive:** stop the app, move `data/models` to the new folder, `sudo chown -R 1000:1000 <folder>`, set `MODELS_PATH=<folder>` and `COMPOSE_FILE=compose.yaml:compose.models.yaml` in `.env`, run `docker compose up -d`.

**Spoolman.** Enter the address under Settings → Connections, then use “Import from Spoolman” under Filaments. The app must be able to reach Spoolman on the network; a login in front of Spoolman is not supported. Stock only changes when you click.

## 5. FAQ

**Do my friends have to create an account?**
Yes, but only once and only through an invite link. Nobody gets in without an invitation.

**What does it cost?**
The app is free (MIT licence). It doesn't process any money. Pay in advance, credit and price negotiation only calculate; payment happens outside the app (cash, PayPal).

**Which files and links work?**
Files: STL, 3MF, STEP, several per request (up to 20, up to 100 MB per upload in total). Links: any link. The app fetches title and image automatically from Printables; for Thingiverse and Cults3D with your own free access; for MakerWorld the friend enters title and image themselves (the site blocks automated access).

**Do I need a domain and HTTPS?**
Only if your friends should reach the app from outside your home network. On your own Wi-Fi, `http://<machine>:8080` is enough.

**Does it run on a Raspberry Pi?**
Yes, on Pi 4 and 5 with a **64-bit** system. A 32-bit system is not supported.

**Where is my data?**
Everything is in `./data` (database, preview images, 3D files), backups in `./backups`. Nothing goes to third parties, except fetching link previews from the respective model sites.

**How do I change my admin password?**
Change `ADMIN_PASSWORD` in the `.env` and run `docker compose up -d`.

**How do I block a friend or reset a password?**
Under **Friends**. Friends can also request a reset email themselves via “Forgot your password?”, provided they have an email in their profile and you have set up emails.

**Which languages does the app come in?**
German, English and French. Everyone chooses their language at the bottom of the page or in their profile; status emails go out in the recipient's language.

**Does it work without email, ntfy or Apprise, with push straight in the app?**
Yes, when PleasePrintit runs on HTTPS (`PUBLIC_URL` starts with `https://`). Then every friend's **profile** shows “Push notifications on this device”. Clicking **Turn on push** and allowing it in the browser is enough; from then on status changes and messages arrive as notifications, even when the app is closed. The same level and the same “pause” apply as for the other ways. You turn on push yourself under **Settings → Notifications** and get new requests and comments. Each device is turned on separately, at most 10 per account. **Send test message** checks it right away. There is nothing to set up: the app creates the key it needs itself and stores it encrypted in the database.

## 6. Troubleshooting

Always look at the log first: `docker compose logs --tail 100 app`. You see the state with `docker compose ps` (the app should be `healthy`).

### 6.1 The container keeps restarting, the log says `KeyError: 'SECRET_KEY'` or `'ADMIN_PASSWORD'`
The `.env` is missing, in the wrong place, or the two lines are empty. It must sit **next to `compose.yaml`** and contain both values. Then `docker compose up -d`.

### 6.2 `unable to open database file` or `Permission denied`
On Linux, `./data` belongs to the wrong user. The app runs as user 1000:
```sh
sudo chown 1000:1000 data backups
docker compose up -d
```

### 6.3 `port is already allocated` / `address already in use`
Port 8080 is already taken. Set another port in the `.env`, e.g. `PORT=8090`, then `docker compose up -d`.

### 6.4 Error `compose.server.yaml: no such file`, or invite links show a foreign address
Your `.env` comes from an older `.env.example` that contained two lines meant for a different server. Delete or comment out these lines in your `.env`:
```
PUBLIC_URL=https://…
COMPOSE_FILE=compose.yaml:compose.server.yaml
```
You only need `PUBLIC_URL` behind an HTTPS proxy, and then with **your** address.

### 6.5 Signing in doesn't work (the page reloads, you are not logged in)
- If `PUBLIC_URL` is set with `https://`, signing in only works over **HTTPS**. Over `http://<ip>:8080` the browser doesn't store the secure cookie. Either open the HTTPS address or remove `PUBLIC_URL`.
- **“Too many failed attempts. Please wait 15 minutes.”** After several wrong sign-ins the IP is blocked for 15 minutes. `docker compose restart app` lifts the block immediately.
- Forgot the admin password: change `ADMIN_PASSWORD` in the `.env`, then `docker compose up -d`.

### 6.6 No emails arrive
1. Are the `SMTP_…` lines set in the `.env`? Under **Friends**, the bottom line says “Status emails: set up”, otherwise it says they are off.
2. For Gmail and other providers use an **app password**, not your normal password.
3. `SMTP_SECURITY` must match the port: `starttls` with port 587, `ssl` with port 465.
4. Under **Profile** there is a **Send test email** button. If sending fails, the reason is in the log (`docker compose logs --tail 50 app`).
5. The recipient must also have an email address in their profile and must not have paused emails. Check the spam folder too.

Alternatively, you can get a push notification via ntfy (**Settings → Notifications**).

### 6.7 “This invitation is invalid or has expired.”
An invite link is valid for **7 days** and can be used **only once**. Create a new one under **Friends**. The short code is also accepted only once.

### 6.8 “The file is too big (max. 100 MB).” or an upload fails with error 413
The app allows up to 100 MB. If a reverse proxy sits in front, it must allow uploads of that size too. For Nginx and Nginx Proxy Manager: `client_max_body_size 110m;`.

### 6.9 No title or preview image for a link
- **MakerWorld** blocks automated access. The friend enters title and image themselves (expandable in the form).
- **Thingiverse and Cults3D** need your own free access: **Settings → Preview & slicer → Link preview**, instructions in the [README](../README.en.md#optional-preview-for-thingiverse-and-cults3d).
- If you changed the `SECRET_KEY` after entering them, the stored credentials can no longer be read. Just enter them again.

### 6.10 On a Raspberry Pi: `exec format error` or the image won't load
The image exists for x86-64 and ARM64. It doesn't work on a 32-bit Raspberry Pi system. Install a 64-bit system (Raspberry Pi OS 64-bit).

### 6.11 After an update everything is different or broken
Your data stays in `./data`. If something is stuck: `docker compose logs --tail 100 app`, then restore from the last backup if necessary (see [Backups](#4-everyday-use-in-the-workshop)). If you don't want to jump to `latest` automatically, use a fixed tag in `compose.yaml`, e.g. `:1.8`.

### 6.12 Push notifications: the section is missing, or nothing arrives
1. **Section missing:** Push is only available on HTTPS. Check that `PUBLIC_URL` in `.env` starts with `https://` and restart the container.
2. **iPhone/iPad:** Push needs iOS 16.4 or later and only works in the installed app. In Safari choose **Share → Add to Home Screen**, open the app from there and turn on push there.
3. **“Notifications are blocked”:** Allow notifications for the site in the browser (padlock next to the address) or in the phone's system settings, then reload.
4. **Test message does not arrive:** Check battery saver or “Do not disturb” on the phone. The server must be able to reach the push services of Google, Mozilla, Apple and Microsoft over HTTPS.
5. **After changing `SECRET_KEY`:** The push key can no longer be read; the app creates a new one and drops the old devices. Turn on push once more on every device.

### Nothing here helps?
Open an [issue](https://github.com/neodk2004/pleaseprintit/issues) and describe what you did and what happened. Attach the relevant part of the log, but **without passwords and without the contents of your `.env`**.
