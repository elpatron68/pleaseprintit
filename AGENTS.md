# AGENTS.md

Guide for AI coding agents (Claude Code, Codex, Copilot, Cursor …) working on this repository.

## What this is

PleasePrintit is a small, self-hosted **3D print request queue** for a private circle (up to ~50 people). Friends join via one-time invite link, submit print requests (model link or STL/3MF/STEP upload, filament, color, quantity), and the admin works through a sorted queue with 3D preview and cost estimate. Status flow: `neu` (submitted) → `geplant` (planned) → `gedruckt` (printed), or `abgelehnt` (rejected, with reason).

**Code comments and commit messages are German.** The UI is translated (German, English, French): write new UI text in German inside `_('…')` (templates, `app.py`) or `t('…')` (`static/*.js`), then add the English and French translation to `i18n.T`. JS strings also go into `i18n.JS_KEYS`. `test_i18n.py` fails on any missing or mismatched translation.

## Layout

| Path | Purpose |
|---|---|
| `app.py` | The whole Flask app: routes, auth, invites, orders, settings, security headers, SQLite schema (`db()`) |
| `models.py` | Validates uploaded 3D files by content (STL/3MF/STEP), dimensions, volume, 3MF thumbnails |
| `preview.py` | Fetches link previews (Open Graph) with SSRF protection — every IP must be public, connects to the checked IP |
| `i18n.py` | Translation table (German key → English, French), language list, privacy-policy templates |
| `mail.py` | SMTP e-mail via stdlib only; disabled when `SMTP_HOST` is empty |
| `ntfy.py` | Push notifications to the workshop via ntfy (JSON publish, stdlib only); topic URL is a setting, token a secret (`NTFY_TOKEN`) |
| `webpush.py` | Web Push to the installed app (RFC 8291 encryption, RFC 8292 VAPID) via `cryptography`; only HTTPS endpoints of the known browser push services. VAPID key lives encrypted in the DB (`secret:VAPID_KEY`); subscriptions in `push_subs` (user_id NULL = workshop). Only offered when `PUBLIC_URL` is HTTPS. `static/sw.js` shows the notification |
| `moonraker.py` | Creality K2 via Moonraker: printer status and uploading a sliced G-code file. Address is a setting, API key a secret (`MOONRAKER_API_KEY`) |
| `creality.py` | CFS slot choice for that upload: Creality’s WebSocket on port 9999 (`colorMatch`, then `multiColorPrint`) |
| `camera.py` | Still and live view from a go2rtc JPEG address the workshop sets, plus the printer timelapse. LAN address, no redirects |
| `backup.py` | Daily `.tar.gz` backups (`--once`, `--check FILE`) |
| `templates/` | Jinja2 templates (`base.html` layout, `_*.html` partials, `mail_*` e-mails) |
| `static/` | Plain JS/CSS, PWA manifest, vendored three.js in `static/three/` (no build step, no npm) |
| `static/occt/` | Vendored [occt-import-js](https://github.com/kovacsv/occt-import-js) 0.0.23 (LGPL-2.1, unmodified) that reads STEP in the browser, see `static/step.js` |
| `test_*.py` | Self-tests, plain `assert`, no framework |
| `compose.yaml` / `compose.dockhand.yaml` | Docker Compose (bind mounts) / Dockhand variant (named volumes, `${VAR}` stack variables) |

## Commands

```sh
pip install -r requirements.txt
python test_app.py && python test_models.py && python test_preview.py && python test_i18n.py && python test_moonraker.py && python test_creality.py && python test_camera.py && python test_backup.py && python test_webpush.py   # each prints OK
docker compose up -d --build                                            # run locally on :8080
```

Tests set `SECRET_KEY`, `ADMIN_PASSWORD` and `DB_PATH` themselves and use a temp directory. CI (`.github/workflows/ci.yml`) runs the tests, validates both compose files and test-starts the Docker image on amd64 and arm64 (QEMU). On push to `main` (and `v*` tags) it then publishes a multi-arch image to `ghcr.io/neodk2004/pleaseprintit`, which both compose files reference (with `build: .` as fallback).

## Conventions

- **Keep it small.** Dependencies are only `flask` and `gunicorn`; prefer the standard library. No ORM, no frontend build, no new packages without a strong reason.
- **Schema changes** go into `db()` in `app.py`: `CREATE TABLE IF NOT EXISTS` plus `ALTER TABLE … ADD COLUMN` guarded by `PRAGMA table_info`. There are no migration files; never drop or rename columns.
- **Always use SQL parameters** (`?`), never string formatting with user input.
- **Security is a feature:** keep the CSP/HSTS headers, login throttling, invite-only signup, per-user limits (open orders, default 50 and adjustable; 500 MB files), content-based file checks and the SSRF guard in `preview.py`. Templates rely on Jinja2 autoescaping — don't use `|safe` on user data.
- **STEP:** occt-import-js needs `eval` (embind) and WebAssembly. It runs only inside its Web Worker; `security_headers()` grants `'unsafe-eval' 'wasm-unsafe-eval'` to `/static/occt/` only. Never add eval to the page CSP. Python can't read STEP, so the order page measures the volume in the browser and posts it once to `/entry/<id>/measure`, which only accepts plausible values.
- **Open in slicer:** `GET /slicer/<token>/<name>` is the only public file route on purpose, because the desktop slicer fetches the file without a session. The token is signed with `itsdangerous` (salt `slicer-part`, payload: id in `parts`) and valid for `SLICER_MAX_AGE` (1 hour), and only the admin's order page creates one. Keep it that way: never sign anything else with this serializer.
- **Several files:** each 3D file is a row in `parts`; `links.file/file_name/size/volume/dims` summarise them. Call `sync_parts()` after every change to `parts`.
- **Mails:** `notify()` sends status mails to friends, `notify_workshop()` mails the admin (setting `notify_email`) on new requests and comments, and `info_mail()` builds both from `mail_info.*`. Respect `users.mute` and the `notify_mute` setting: muted means no mail, but the address is kept. `notify_workshop()` also pushes via `ntfy.send()` when `ntfy_url` is set and `ntfy_mute` is not; the ntfy URL is admin-set and may be a LAN host, so it deliberately bypasses the `preview.py` SSRF guard.
- **Comments and photos:** `comments` (user_id NULL = workshop) and the columns `links.note` (admin only, never shown to friends) and `links.photo` (served via `/img/<name>` with the same permission check as the preview image).
- The container runs as uid 1000 with a read-only filesystem; only `/data` and `/backups` are writable.
- Configuration comes from environment variables only (see `.env.example`). Never commit `.env`, secrets or real personal data; screenshots use demo data.
- Add or extend a test in the matching `test_*.py` for any non-trivial change.
- **Changelog:** every user-visible change gets a line in both `CHANGELOG.md` (German) and `CHANGELOG.en.md` (English), first under `## [Unreleased]`. On a release, rename that section to `## [x.y.z] – YYYY-MM-DD` and add the compare link at the bottom, before tagging `vx.y.z`.

## Security issues

Report privately as described in [SECURITY.md](SECURITY.md), not in public issues.
