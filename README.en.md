<p align="center">
  <img src="static/logo.svg" alt="PleasePrintit logo" width="112">
</p>

<h1 align="center">PleasePrintit – Self-Hosted 3D Print Request &amp; Queue Manager</h1>

<p align="center"><a href="README.md">Deutsch</a> · <b>English</b></p>

<p align="center">
  <b>The little print shop for your 3D printer.</b><br>
  Friends submit print requests, you work through them in order. No more links buried in chat history.
</p>

<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/actions/workflows/ci.yml"><img src="https://github.com/neodk2004/pleaseprintit/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/Raspberry%20Pi-ARM64-C51A4A?logo=raspberrypi&logoColor=white" alt="Runs on Raspberry Pi (ARM64)">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green" alt="License: MIT"></a>
</p>
<p align="center">
  <a href="https://ko-fi.com/E8R028M0YO"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support me on Ko-fi"></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/hero-en-dark.png">
    <img src="docs/hero-en-light.png" alt="Queue, order with 3D preview and phone view of PleasePrintit" width="100%">
  </picture>
</p>

<p align="center">
  <a href="#live-demo">Live demo</a> ·
  <a href="#activity">Activity</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#features">Features</a> ·
  <a href="#which-tool-is-right-for-you">Comparison</a>
</p>
<p align="center">
  <a href="docs/MANUAL.md">Manual</a> ·
  <a href="docs/API.en.md">API</a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#prebuilt-image-only-no-git">Prebuilt image</a> ·
  <a href="#alternative-with-dockhand">Dockhand</a> ·
  <a href="#first-steps-as-admin">First steps</a> ·
  <a href="#updating">Updating</a> ·
  <a href="#data-and-backups">Backups</a> ·
  <a href="#contributing">Contributing</a>
</p>

---

> [!TIP]
> **More than one printer?** The **[PleasePrintit Farm](https://github.com/neodk2004/pleaseprintit-farm)** edition is out as **version 1.0**: several printers with their own queues, drag-and-drop assignment and sign-in with OpenID Connect (SSO). Feedback is welcome as an [issue in the Farm repo](https://github.com/neodk2004/pleaseprintit-farm/issues).

If you own a 3D printer, you know the drill: “Could you print this for me?”, plus a link, somewhere between holiday photos and voice messages. **PleasePrintit** collects those requests in one place. Friends sign up through a personal invite link, submit models with filament, color and quantity, and can check the progress of their request at any time. You get a tidy queue with previews and work through it at your own pace.

Built for a private circle of a handful up to about 50 people, self-hosted with Docker, no cloud, no tracking.

> **Note:** The app speaks **German, English and French** – everyone picks their language at the bottom of the page or in their profile. Menu names in this guide are given in German with the English meaning in brackets.

## Live demo

Try it yourself, no installation needed: **[demo.neodk.ipv64.de](https://demo.neodk.ipv64.de)**

| Sign in as | Name | Password |
| --- | --- | --- |
| Workshop (admin) | `admin` | `demo1234` |
| Friend | `clara` | `demo1234` |

The demo holds sample data and resets every 3 hours. Mail, links, settings and new accounts are disabled. Please do not enter anything real.

## Activity

<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/commits/main"><img src="https://img.shields.io/github/last-commit/neodk2004/pleaseprintit?color=e8620f" alt="Last commit"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/neodk2004/pleaseprintit?color=e8620f" alt="Commits per month"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/issues"><img src="https://img.shields.io/github/issues/neodk2004/pleaseprintit" alt="Open issues"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/pulls"><img src="https://img.shields.io/github/issues-pr/neodk2004/pleaseprintit" alt="Open pull requests"></a>
  <img src="https://img.shields.io/github/repo-size/neodk2004/pleaseprintit" alt="Repository size">
</p>
<p align="center">
  <a href="https://github.com/neodk2004/pleaseprintit/stargazers"><img src="https://img.shields.io/github/stars/neodk2004/pleaseprintit?style=social" alt="GitHub stars"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/watchers"><img src="https://img.shields.io/github/watchers/neodk2004/pleaseprintit?style=social" alt="Watchers"></a>
  <a href="https://github.com/neodk2004/pleaseprintit/forks"><img src="https://img.shields.io/github/forks/neodk2004/pleaseprintit?style=social" alt="Forks"></a>
</p>

<p align="center">
  <img src="https://repobeats.axiom.co/api/embed/9b0f452afa10ecb07d7a3c37da9e1453b1e60937.svg" alt="Repository activity (Repobeats)" width="100%">
</p>

<p align="right"><a href="#readme">↑ Back to top</a></p>

## How it works

```mermaid
flowchart LR
    A["✉️ Invite link<br>from the admin"] --> B["📝 Friend submits<br>a print request"]
    B --> C["📥 Submitted"]
    C --> D["🗓️ Planned"]
    D --> E["✅ Printed"]
    C -.-> F["❌ Rejected<br>with a reason"]
```

| | For your friends | For you |
|---|---|---|
| **1** | Open the invite link, choose a name and password | Create an invite link under **Freunde** (friends) and send it |
| **2** | **Neuer Auftrag** (new request): paste a link or upload STL, 3MF or STEP, pick filament, color and quantity | Review the queue with preview, weight and cost |
| **3** | Follow the status, optionally by e-mail | Plan, print, mark as done |

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Screenshots

<p align="center">
  <img src="docs/auftraege.en.png" alt="Print queue with status, filament, weight and material cost" width="49%">
  <img src="docs/auftrag-3d.en.png" alt="Print request with rotatable 3D preview, progress and cost estimate in dark mode" width="49%">
</p>
<p align="center">
  <img src="docs/rueckfragen.en.png" alt="A request as a friend sees it, with the position in the queue and questions to the workshop" width="49%">
  <img src="docs/foto-nochmal.en.png" alt="A printed request with a photo of the finished print and a “Print again” button in dark mode" width="49%">
</p>
<p align="center"><sub>Top left: the print queue. Top right: a request with 3D preview. Bottom left: position in the queue and questions. Bottom right: photo of the finished print and “Print again”. All names, models and photos are demo data. The screenshots show the German interface.</sub></p>

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Features

**At a glance.** Below you see who sees what, and every feature in detail (click to expand).

<table>
<tr>
<td align="center" width="33%">🔗<br><b>Link or file</b><br><sub>Any link, STL, 3MF, STEP</sub></td>
<td align="center" width="33%">🧊<br><b>3D preview</b><br><sub>Rotate, size, fits the bed?</sub></td>
<td align="center" width="33%">🖨️<br><b>Open in slicer</b><br><sub>Orca, Bambu Studio, Creality</sub></td>
</tr>
<tr>
<td align="center" width="33%">📊<br><b>Clear status &amp; shipping</b><br><sub>Progress bar, tracking number</sub></td>
<td align="center" width="33%">💬<br><b>Questions</b><br><sub>Right on the request, with e-mail</sub></td>
<td align="center" width="33%">📸<br><b>Photo + Print again</b><br><sub>Picture of the finished print</sub></td>
</tr>
<tr>
<td align="center" width="33%">🪙<br><b>Pay in advance &amp; negotiate price</b><br><sub>Tick, credit or offer</sub></td>
<td align="center" width="33%">📦<br><b>Archive &amp; statistics</b><br><sub>Search, grams, cost per month</sub></td>
<td align="center" width="33%">🌍<br><b>DE · EN · FR</b><br><sub>App and status e-mails</sub></td>
</tr>
<tr>
<td align="center" width="33%">🧵<br><b>Spoolman</b><br><sub>Stock, colours, prices</sub></td>
<td align="center" width="33%">🔄<br><b>Bambuddy</b><br><sub>Colours, prices, stock</sub></td>
<td align="center" width="33%">💾<br><b>One-click backup</b><br><sub>Download and restore</sub></td>
</tr>
</table>

### Who sees what?

| 🧑‍🤝‍🧑 For your friends | 🛠️ For you (workshop) |
|---|---|
| Paste a link or upload a 3D file, pick filament, color and quantity | Queue with preview, weight and cost, filter and search |
| 3D preview and a check whether the model fits the print bed | Open the file in your slicer with one click, internal note only you see |
| Follow the status, **queue position**, e-mails if wanted (can be paused) | Set the status, reject with a reason in one click, e-mail on a new request |
| Ask and answer **questions** on the request | Answer questions, the other side gets an e-mail |
| See the photo of the finished print, **print again** with one click | Upload a photo (goes out with the “Printed” e-mail) |
| “Printed for you” on the profile, optionally see credit and price | Pay in advance per friend, top up credit, statistics, archive |
| – | Printer **maintenance** with reminders and history |

### All features in detail

<details open>
<summary><b>📥 Submitting requests</b></summary>

- 🔗 **Requests by link or file:** a link to Printables, MakerWorld or Thingiverse, or your own STL, 3MF or STEP files, several per request (you choose which count towards the price). Title and preview image are fetched automatically: for Printables with no extra setup, for Thingiverse and Cults3D with your own free access (see the [guide](#optional-preview-for-thingiverse-and-cults3d)). **MakerWorld blocks automatic fetching**: there you enter the title and an image yourself (collapsible in the form). As an experimental option the workshop can turn on fetching through the model API (Settings → Connections → Link preview); MakerWorld’s terms of service do not allow it, the choice is yours.
- 🧊 **3D preview in the browser:** rotate the model, see its dimensions, and check whether it fits your build plate. STEP files from CAD programs are read and measured right in the browser, too.
- 🎨 **Filaments and colors:** you maintain what you have in stock. Friends pick from it or choose “Random”. Add a price per kg to get a material cost estimate.
- ✏️ **Edit and delete your own requests:** while a request is “new”, the friend can change the title, quantity and filament, or delete it. The workshop gets notified.

</details>

<details>
<summary><b>🛠️ Workshop routine</b></summary>

- 📱 **App on the home screen:** on phones and tablets the app shows after sign-in how to add it.
- 🖨️ **Open in slicer:** one click on a request opens the 3D file directly in OrcaSlicer, Bambu Studio or Creality Print on your computer; with several files the button asks which one. Pick which buttons appear in the settings.
- 🖨️ **Creality K2 via Moonraker (optional):** printer status in the queue, send sliced G-code straight from the request and start it with the chosen CFS slot. With a go2rtc camera you get a live view, a still and a timelapse on the request (**Settings → Printer**).
- ❓ **Help for beginners:** The “How it works” page explains the process to new friends (FAQ, house rules, printer). Edit its texts and a sign-in welcome under **Settings → Workshop**.
- 🔧 **Printer maintenance:** tasks per printer with an interval in days, sorted into **Overdue**, **Coming up** and **Done**, with a history and a reminder by e-mail, ntfy or push (from 8 a.m., can be switched off per task). Ready-made templates with guide values for 38 printer models. Only the workshop sees the page.
- ✅ **Track your build plates:** Stored G-code files sit in a collapsible list and are ticked off as printed, by hand or through Moonraker.
- 📦 **Archive with search:** printed and rejected requests move to the archive after a configurable period or with a button (several at once). Find them again by title, file, friend or date range.
- 📈 **Statistics:** requests, grams and material cost per month, popular filaments and colors, waiting time and rejection reasons for you. Every friend sees their own numbers on their profile.
- 🎨 **Your own look:** Under Settings → Workshop you give your workshop its **own name** and pick one of **nine designs** with their own layout, in light and dark: Workshop, Forest, Blueprint, Glass, Aurora, Panel, Terminal, Newspaper and Pop. The name, accent colour, font and logo colour also go into the **status emails** (with a plain-text version), so they are clearly recognisable as coming from your workshop.

</details>

<details>
<summary><b>📣 Status and contact</b></summary>

- 📊 **Clear status:** submitted → planned → printed (then either pickup → picked up, after the workshop suggests two to four times and the friend picks one, or for shipped requests on its way → delivered, with a tracking number), or rejected with a reason, shown as a progress bar of hexagons with a filament thread that gets thicker from step to step. Optional e-mail notifications that can be paused anytime. Friends see their position in the queue.
- 💬 **Questions on a request:** friend and workshop write to each other right on the request, and the other side gets an e-mail. Plus a shared note with a history (who changed what and when) and an internal note only you can see.
- 🔄 **Filaments from Bambuddy (optional):** sync types, colours, prices per kg and stock from your [Bambuddy](https://wiki.bambuddy.cool) by button or on a schedule; used-up colours disappear and low stock is flagged (**Settings → Connections** and **Filaments**, an API key with “Read Status” is enough). If the currencies differ, the app converts with Frankfurter reference rates.
- 🔐 **OpenID Connect sign-in (optional):** e.g. through Authentik, off by default.
- 🧵 **Spoolman (optional):** import materials (including custom ones such as “PLA Basic”), colours, stock and prices from [Spoolman](https://github.com/Donkie/Spoolman) by button or on a schedule; friends no longer see used-up or removed colours, and renames are followed.
- 📬 **E-mail or push on new requests:** you're notified as soon as someone submits something or asks a question, by e-mail and/or as a push notification on your phone via [ntfy](https://ntfy.sh) (self-hosted works too, see the [guide](#optional-push-notifications-via-ntfy)).
- 🔌 **Interface (API) with tokens:** a script at the printer can set orders to “Planned” or “Printed” and report the measured consumption per filament and color. The friend then sees the real cost instead of the estimate. You create tokens with permissions under **Settings → Preview & slicer**, see the [API reference](docs/API.en.md).
- 🔔 **Browser push:** friends and the workshop switch push on per device and get notifications straight on their phone or in the browser, without an extra app. Needs HTTPS; on an iPhone the app must be added to the home screen.
- 🔔 **Friends choose their way:** In their profile each friend sets up e-mail, ntfy (the workshop’s server), Apprise or browser push and chooses whether they get every change, only the result or no status notifications. Anyone without a way sees a notice, and you see them in the friends list.
- 📸 **Photo of the finished print:** your friend sees it on the request and gets it with the “Printed” e-mail. With **“Print again”** they can reorder the same thing in one click.

</details>

<details>
<summary><b>💶 Money</b></summary>

- 💶 **“Printed for you”:** every friend sees on their profile how many parts you printed for them and roughly what the material cost. You see the total per person in the friends list. Just so nobody has to guess.
- ☕ **Tip button:** add your PayPal.me or Ko-fi link and friends see a button on printed requests. The app itself handles no money.
- 🤝 **Negotiate the price:** You send an offer, the friend accepts or makes a counteroffer, and you accept or offer again. Nothing is printed or charged until the price is agreed. Handy for big orders.
- 💱 **Selectable currency:** Euro, US dollar, pound, franc and more, shown with its code (e.g. USD). Nothing is converted.
- 🪙 **Pay in advance (optional):** switch it on per friend when filament costs should be settled before printing. Two ways: a “paid” tick per request, or a credit account you top up that every request is paid from (rejected ones are refunded). The price is filament cost plus a percentage surcharge for power, wear and failed prints. Credit is deducted when you accept the request (“planned”); without payment it cannot be accepted. You can turn the cost estimate on the request (materials only or full, simple or with power, labor and upkeep) into the price with one click. The money changes hands outside the app (cash, PayPal); it only calculates and remembers the status.

</details>

<details>
<summary><b>🔒 Operation and security</b></summary>

- 🎟️ **Invite only:** invite links are valid for 7 days and can be used once. Accounts can be disabled, “forgot password” works via e-mail.
- ⚖️ **Fair limits:** by default at most 50 open requests (adjustable) and 500 MB of 3D files per person.
- 🌍 **German, English, French:** everyone picks their language at the bottom of the page or in their profile. It applies to the whole app and to status emails, which are always sent in the recipient’s language.
- 📱 **Mobile friendly:** installable on the home screen (PWA), with light and dark theme.
- 📄 **Legal notice and privacy page** (German *Impressum* / *Datenschutz*) built in, unreadable for address scrapers. The privacy page extends itself as soon as ntfy, Apprise or push are used.
- 🍓 **Runs almost anywhere:** prebuilt image for x86 and ARM64, including a Raspberry Pi 4/5 with a 64-bit OS. About 50 MB of RAM when idle, SQLite instead of a database server, HTTPS optional.
- 💾 **Daily backups** with a verification tool, the last 14 are kept.
- 📦 **One-click system backup:** download it and upload it again after a reinstall; 3D files on their own drive if you like.
- 🔒 **Secure by default:** SSRF protection when fetching previews, CSP and HSTS headers, brute-force throttling on logins, container without extra privileges and with a read-only file system. The STEP reader runs isolated in a Web Worker.

</details>

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Which tool is right for you?

There are now three free, self-hosted tools for print requests. They come in different sizes, and each has its place.

✅ yes · 🟡 with limits · ➖ not available (or not mentioned in the README)

| | <img src="static/logo.svg" alt="" height="22" align="absmiddle"> **PleasePrintit** | [PrettyPleasePrint](https://github.com/danileau/prettypleaseprint) | [STL Quest](https://github.com/richardsolomou/stl.quest) |
|---|---|---|---|
| **🎯 Built for** | **friends**, one printer | small office, one printer | hobby up to print farm |
| **📥 Submit and prepare** | | | |
| Request by link | Any link; title and image automatic for Printables, Thingiverse, Cults3D (with token) | 🟡 Printables only (opt-in) | five sites incl. MakerWorld |
| 3D preview | ✅ with build-plate check | ✅ | ✅ |
| Open in slicer | ✅ Orca, Bambu Studio, Creality Print, no extra software | 🟡 only with a helper app you have to install (PrusaSlicer, Orca, Bambu Studio, Elegoo, Cura) | ➖ |
| **💬 Working together** | | | |
| Questions on the request | ✅ | ✅ | ➖ |
| Internal note just for you | ✅ | ➖ | 🟡 notes |
| E-mails | ✅ new request, status, questions, can be paused | ✅ new request, status, comments, can be turned off | 🟡 only “ready to collect” |
| Push to your phone | ✅ via ntfy, self-hosted server works too | 🟡 in-app notifications only | ➖ |
| Queue position for friends | ✅ | ➖ | ➖ |
| Photo of the finished print | ✅ on the request and in the e-mail | ➖ | ➖ |
| Print again | ✅ | ✅ | ➖ |
| **💶 Cost and planning** | | | |
| Material cost | ✅ per request and per friend | ➖ | ➖ |
| Pay in advance (tick or credit) | ✅ optional, per friend | ➖ | ➖ |
| Spoolman / Bambuddy | ✅ import by button | ➖ | ✅ Spoolman stock, print reports from Bambuddy |
| Several printers | 🟡 [Farm edition](https://github.com/neodk2004/pleaseprintit-farm) | ➖ | ✅ with auto-assignment |
| **🔌 Integration** | | | |
| API | ✅ tokens with scopes (read, report status and consumption, create orders) and webhooks, e.g. for scripts at the printer ([reference](docs/API.en.md)); no OpenAPI file yet | ✅ full JSON API with OpenAPI and Swagger, but only with the session token (no separate key, no scopes, 20 minutes idle) | ✅ tokens (read only, read and write, slicer worker), plus webhooks and an MCP server |
| **🔒 Operation** | | | |
| Sign-in | invite + password, SSO in the Farm edition | invite, passkeys, SSO | invite, SSO, 2FA |
| Backup | ✅ daily, download and restore in the web interface | 🟡 manual, following the guide | ✅ automatic |
| Raspberry Pi (ARM64) | ✅ | 🟡 x86 only | ✅ |
| Server needs | **SQLite, ~50 MB RAM** | Postgres, ~1 GB RAM, HTTPS required | SQLite or Postgres |
| UI language | German, English, French | English | English, French, German |
| License | MIT | AGPL-3.0 | AGPL-3.0 |

<sub>As of November 2026 (Spoolman/Bambuddy and backup: December 2026), based on each project's README. Something wrong? Please open an issue.</sub>

**What PleasePrintit deliberately leaves out:** an API, single sign-on and multiple printers (the last two are in the Farm edition), real payment processing (payment services, bank details). That keeps it small: a handful of Python files you can read in an evening, started with one command.

| You … | Then pick |
|---|---|
| 🧑‍🤝‍🧑 print for **friends and family** and want to know what it costs | **PleasePrintit** |
| 🖨️ print for friends on **several printers**, want to spread requests over them and already have SSO | **[PleasePrintit Farm](https://github.com/neodk2004/pleaseprintit-farm)** |
| 🏢 have **one printer in an office**, want to discuss requests and already have SSO | **PrettyPleasePrint** |
| 🏭 run **several printers or a small print farm** | **STL Quest** |

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Getting started

You need Docker with Compose. The prebuilt image is available for x86 and ARM64, so it also runs on a Raspberry Pi 4/5 with a 64-bit OS.

```sh
git clone https://github.com/neodk2004/pleaseprintit.git
cd pleaseprintit
cp .env.example .env        # then change ADMIN_PASSWORD and SECRET_KEY
mkdir -p data backups
sudo chown 1000:1000 data backups   # Linux only: the app runs as user 1000 inside the container
docker compose up -d
```

Compose pulls the prebuilt image from `ghcr.io/neodk2004/pleaseprintit`. Prefer to build it yourself? Use `docker compose up -d --build`.

The app is then available at `http://<your-host>:8080` (different port: set `PORT` in `.env`). Log in with the name **admin** and your `ADMIN_PASSWORD`.

Generate random values for the secrets with:

```sh
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Configuration (`.env`)

| Variable | Required | Description |
|---|---|---|
| `ADMIN_PASSWORD` | yes | password for the `admin` account |
| `SECRET_KEY` | yes | long random string used to sign sessions |
| `PORT` | no | port on the host, default `8080` |
| `PUBLIC_URL` | no | public HTTPS address behind a reverse proxy (for invite links and secure cookies) |
| `TZ` | no | time zone, default `Europe/Berlin` |
| `SMTP_HOST` | no | mail server; leave empty to disable e-mails |
| `SMTP_PORT` | no | default `587` (or `465` with `ssl`) |
| `SMTP_SECURITY` | no | `starttls` (default), `ssl` or `none` |
| `SMTP_USER`, `SMTP_PASSWORD` | no | login for the mail server (use an app password) |
| `SMTP_FROM` | no | sender, e.g. `PleasePrintit <print@example.org>` |
| `NTFY_TOKEN` | no | access token for ntfy push notifications, alternative to the settings ([guide](#optional-push-notifications-via-ntfy)) |
| `PLEASEPRINTIT_ENV_FILE` | no | path to a dotenv-style file with additional configuration; explicit environment variables take precedence |

For Swarm, Kubernetes or similar deployments, configuration can be injected as a mounted file instead of individual environment variables. Set `PLEASEPRINTIT_ENV_FILE` as an environment variable and mount a file containing one `KEY=VALUE` entry per line, for example:

```dotenv
SECRET_KEY=long-random-string
ADMIN_PASSWORD=your-password
SMTP_PASSWORD="an app password"
```

Values are taken literally; only surrounding quotes are removed. Comments (a whole line, or ` #` after a value) and optional `export ` prefixes are supported. Non-empty environment variables are not overwritten by the file.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Prebuilt image only (no Git)

The image is published as a [GitHub package](https://github.com/neodk2004/pleaseprintit/pkgs/container/pleaseprintit) at `ghcr.io/neodk2004/pleaseprintit`. It is public, no login needed. You don't need the source code, two files are enough:

```sh
mkdir pleaseprintit && cd pleaseprintit
curl -fsSLO https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/compose.yaml
curl -fsSL -o .env https://raw.githubusercontent.com/neodk2004/pleaseprintit/main/.env.example
nano .env                   # change ADMIN_PASSWORD and SECRET_KEY
mkdir -p data backups
sudo chown 1000:1000 data backups   # Linux only
docker compose up -d
```

Compose picks the right image for your machine (x86 or ARM64). The app and the daily backup then run exactly as described above.

**Just want to try it?** A single command does it, but without the daily backup:

```sh
docker run -d --name pleaseprintit -p 8080:8000 \
  -e ADMIN_PASSWORD=your-password -e SECRET_KEY=long-random-string \
  -v pleaseprintit-data:/data ghcr.io/neodk2004/pleaseprintit:latest
```

**Which version?** The image comes with several tags:

| Tag | Meaning |
|---|---|
| `latest` | always the newest state, updated with every change |
| `1.0` | stays on version 1.0 but receives bug fixes (1.0.1, 1.0.2 …) |
| `1.0.0` | exactly this version, never changes |

If you'd rather decide yourself when to update, replace both `:latest` in `compose.yaml` with e.g. `:1.0`. All versions are listed under [Releases](https://github.com/neodk2004/pleaseprintit/releases).

**Update:** `docker compose pull && docker compose up -d`. Your data in `./data` is kept.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Alternative: with Dockhand

If you use [Dockhand](https://dockhand.pro), no terminal is needed:

1. **GitHub access (private repo only):** on GitHub go to *Settings → Developer settings → Fine-grained tokens* and create a token for this repository only, with *Contents: Read-only*. In Dockhand, add it as the repository’s *Credential* (username = GitHub name, password = token).
2. **Create the stack:** *Stacks → From Git*, enter the repository URL, branch `main`, compose file `compose.dockhand.yaml`, and **enable “Build images on deploy”**.
3. **Stack variables:**

   | Variable | Required | Note |
   |---|---|---|
   | `ADMIN_PASSWORD` | yes | mark as *secret* |
   | `SECRET_KEY` | yes | long random string, mark as *secret* |
   | `PORT` | no | default `8080` |
   | `PUBLIC_URL` | no | only behind an HTTPS proxy; without it no "Forgot password?" mails |
   | `TZ` | no | default `Europe/Berlin` |
   | `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | no | for status e-mails, mark the password as *secret* |
   | `OIDC_…`, `LOCAL_LOGIN` | no | OpenID Connect sign-in (see below), mark `OIDC_CLIENT_SECRET` as *Secret* |

4. **Deploy.** The app is then available at `http://<your-host>:8080` or on the `PORT` you chose.

With this variant, data and backups live in Docker volumes (`<stack>_data`, `<stack>_backups`) instead of folders, so no `chown` is needed. Dockhand pulls updates via sync or webhook.

> [!CAUTION]
> **Do not delete the volumes when removing the stack, or your data is gone.**

<p align="right"><a href="#readme">↑ Back to top</a></p>

## First steps as admin

1. Under **Einstellungen** (settings), enter your build plate size, your filaments and colors, and the legal notice.
2. Under **Freunde** (friends), click **Einladungslink erzeugen** (create invite link) for each friend and send them the link. A link is valid for 7 days and can be used once.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Optional: preview for Thingiverse and Cults3D

Printables works without any extra setup. Thingiverse and Cults3D block fetching their web pages. With your own free access, the app gets title and image through their official APIs. You set this up **once as the operator**, your friends need nothing.

**Thingiverse**
1. Sign in at [thingiverse.com/developers](https://www.thingiverse.com/developers) and create an app (a name and a short description are enough).
2. Copy the app's **app token**.
3. In PleasePrintit: **Einstellungen → Vorschau & Slicer → Link-Vorschau** (Settings → Preview & slicer → Link preview) → paste it under “Thingiverse: app token” → **Speichern** (save).

**Cults3D**
1. In your Cults3D account (API section), create an **API key**.
2. In PleasePrintit: **Einstellungen → Vorschau & Slicer → Link-Vorschau** → enter “Cults3D: nickname” (your username) and “Cults3D: API key” → **Speichern**.

The values are stored **encrypted** (the key is derived from your `SECRET_KEY`) and never shown again. An empty field keeps the stored value, “Entfernen” (remove) deletes it. If you change `SECRET_KEY`, enter the access again. Alternatively set `THINGIVERSE_TOKEN`, `CULTS3D_USER` and `CULTS3D_KEY` in `.env`, which takes precedence. Without access it stays at the fallback: your friend enters title and image when submitting.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Optional: push notifications via ntfy

Instead of or in addition to e-mail, PleasePrintit sends a push notification to your phone whenever a friend submits a print request or asks a question. This uses [ntfy](https://ntfy.sh), either ntfy.sh or your own ntfy server (also on your home network, e.g. `http://192.168.1.5:8081/print`). No SMTP access is needed for this.

1. In the ntfy app (Android, iOS or web), subscribe to a topic, e.g. `print`. On ntfy.sh topics are public, so pick a name that is hard to guess.
2. In PleasePrintit: **Einstellungen → Benachrichtigungen → Push-Nachricht über ntfy** (Settings → Notifications → Push notification via ntfy) → enter the full address under “Topic address”, e.g. `https://ntfy.example.org/print`.
3. If your topic is protected, enter an **access token** (`tk_…`, in ntfy under Account → Access tokens) or `user:password` under “Access”. It needs write access to the topic.
4. **Save**, then **Send test message**. If it fails, the reason is shown right above, e.g. `HTTP Error 403: Forbidden` for wrong access.

The notification names the request, filament and quantity (for questions, the text). Tapping it opens the request. With `PUBLIC_URL` set it also shows the app icon. Like the link preview access, the token is stored **encrypted** and never shown again. Alternatively set `NTFY_TOKEN` in `.env`, which takes precedence. “Pause push notifications” keeps everything saved but sends nothing. An empty address turns ntfy off.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## How it works for your friends

1. Open the personal invite link and choose a name and a password (at least 8 characters).
2. Click **Neuer Auftrag** (new request), paste a model link **or** upload an STL, 3MF or STEP file, choose filament and color (“Random” = you decide), set the quantity, done.
3. Follow the status: **Eingereicht** (submitted) → **Geplant** (planned) → **Gedruckt** (printed), or **Abgelehnt** (rejected) with a reason.
4. Optional: add an e-mail address under **Profil** (profile) to get status updates and to be able to reset a forgotten password.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Optional: sign-in with OpenID Connect

If you already run a provider such as Authentik, you can sign in through it. Without `OIDC_ISSUER` the feature is completely off.

1. Create a confidential application at your provider with the redirect URI `https://print.example.org/sso/callback`.
2. Add this to `.env` and run `docker compose up -d`:

```dotenv
OIDC_ISSUER=https://auth.example.org/application/o/pleaseprintit/
OIDC_CLIENT_ID=...
OIDC_CLIENT_SECRET=...
OIDC_NAME=Authentik
PUBLIC_URL=https://print.example.org
```

New accounts still need an invitation, existing accounts can be linked in the profile, and `admin` signs in with its password.

| Setting | Default | Behavior |
|---|---|---|
| `LOCAL_LOGIN` | `true` | `false`: OIDC sign-in only, including for the admin. Requires an `admin` group in `OIDC_GROUP_MAPPING`, otherwise the app does not start. Test OIDC admin access before switching. |
| `OIDC_AUTO_CREATE_USERS` | `false` | `true`: create accounts without an invitation |
| `OIDC_AUTOLOGIN` | `false` | `true`: redirect straight to the provider (`/?autologin=0` shows the sign-in page) |
| `OIDC_SCOPES` | `openid profile` | space-separated, `openid` is required |
| `OIDC_GROUP_MAPPING` | unset | groups from the ID token, e.g. `'{"admin":["ppp-admins"],"user":["ppp-users"]}'`. With a mapping, only members of these groups can sign in. |

`ADMIN_PASSWORD` is still needed with `LOCAL_LOGIN=false` to download or restore backups.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Making it reachable from the internet

Put the app behind a reverse proxy with HTTPS, e.g. Nginx Proxy Manager, Caddy or Traefik, and set the address as `PUBLIC_URL` in `.env`. Once the proxy is in place, you can restrict the port in `compose.yaml` to `127.0.0.1:${PORT:-8080}:8000`.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Data and backups

- All data lives in `./data` (database, preview images, 3D files).
- The `backup` container writes a daily backup to `./backups`, the last 14 are kept.
- Back up now: `docker compose run --rm backup python backup.py --once`
- Verify a backup: `docker compose run --rm backup python backup.py --check /backups/<file>.tar.gz`
- Restore: stop the app, extract the archive into `./data`, start the app.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Updating

```sh
git pull
docker compose pull
docker compose up -d
```

If you build it yourself, use `git pull && docker compose up -d --build` instead.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Tests

<details>
<summary>Run the tests locally</summary>

```sh
pip install -r requirements.txt
python test_app.py && python test_models.py && python test_preview.py && python test_i18n.py
```

</details>

Every push runs the tests, validates the compose files and test-starts the Docker image on x86 and ARM64 via GitHub Actions. When everything is green, the prebuilt image on ghcr.io is updated. Dependabot checks for outdated dependencies once a week.

<p align="right"><a href="#readme">↑ Back to top</a></p>

## Contributing

- 🐞 **Found a bug or have an idea?** Just open an [issue](https://github.com/neodk2004/pleaseprintit/issues), in English or German.
- 💬 **Questions, experiences or just want to say hi?** Share how you use PleasePrintit and chat with others in the [Discussions](https://github.com/neodk2004/pleaseprintit/discussions).
- 🔐 **Security issue?** Please don’t report it publicly, follow [SECURITY.md](SECURITY.md) instead.
- 📝 **What's new?** All changes per version are listed in [CHANGELOG.en.md](CHANGELOG.en.md).
- 🤖 **Working on the code with an AI agent?** Layout, commands and conventions are in [AGENTS.md](AGENTS.md).
- ⭐ **Like the project?** A star helps others find it. If you want, buy me a coffee on [Ko-fi](https://ko-fi.com/E8R028M0YO).

<p align="right"><a href="#readme">↑ Back to top</a></p>

## License

[MIT](LICENSE): free to use, modify and share, as long as the license notice is kept.
