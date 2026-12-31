import base64
import csv
import functools
import hashlib
import hmac
import http.client
import io
import json
import os
import re
import secrets
import shutil
import sqlite3
import tarfile
import tempfile
import threading
import time
import urllib.request
import zlib
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from math import isfinite
from statistics import median
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse

from config import load_env_file

load_env_file()

from authlib.integrations.flask_client import OAuth
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from itsdangerous import BadSignature, URLSafeTimedSerializer
from PIL import Image
from flask import Flask, abort, g, jsonify, has_request_context, redirect, render_template, request, send_file, send_from_directory, session, url_for
from markupsafe import Markup, escape
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.routing import IntegerConverter
from werkzeug.security import check_password_hash, generate_password_hash

import backup
import camera
import creality
import i18n
import mail
import moonraker
import ntfy
import push
import webpush
from models import MAX_MODEL, embedded_thumbnail, fits, model_kind, volume_cm3
from preview import MAX_IMAGE, image_ext, preview, shrink

app = Flask(__name__)
app.url_map.converters["int"] = functools.partial(IntegerConverter, max=2 ** 63 - 1)
# Hinter dem Nginx Proxy Manager: echte Besucher-IP und https aus den Weiterleitungs-Headern übernehmen
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
app.secret_key = os.environ["SECRET_KEY"]
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")   # z. B. https://druck.example.de
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=PUBLIC_URL.startswith("https://"),
                  PERMANENT_SESSION_LIFETIME=30 * 24 * 3600,
                  MAX_CONTENT_LENGTH=MAX_MODEL + 1_000_000)


@functools.lru_cache(maxsize=None)
def static_version(filename):
    """Kurzer Stand einer Datei aus static/ (Änderungszeit und Größe). Das Image ist schreibgeschützt,
    also ändert sich der Wert erst mit einem neuen Deploy. Nur Dateien: Ordner wie three/addons/ stehen
    als Präfix in der Importmap und müssen auf „/“ enden, ein ?v=… dahinter macht den Eintrag ungültig."""
    path = os.path.join(app.static_folder, filename)
    if not filename or not os.path.isfile(path):
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    return format(int(st.st_mtime) ^ st.st_size, "x")


@app.url_defaults
def static_cache_buster(endpoint, values):
    """Hängt ?v=… an jede url_for('static', …): Nach einem Update hat style.css & Co. eine neue Adresse,
    sonst zeigt der Browser (vor allem die installierte App) noch tagelang das alte CSS aus dem Cache."""
    if endpoint == "static" and "v" not in values:
        v = static_version(values.get("filename", ""))
        if v:
            values["v"] = v
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
# Öffentliche Demo (DEMO=1): nur Aufträge ansehen und bearbeiten, alles andere ist gesperrt (kein Mailversand, keine
# fremden Server, keine Einstellungen, keine neuen Konten). Die Daten setzt der Betreiber regelmäßig zurück.
DEMO = os.environ.get("DEMO") == "1"
DEMO_POST = {"login", "logout", "set_lang", "create_order", "set_status", "add_comment", "save_note", "cancel_order",
             "resubmit", "repeat", "edit_order", "archive", "save_look", "save_requestor_note"}
if DEMO:
    app.config["MAX_CONTENT_LENGTH"] = 8_000_000
DB = os.environ.get("DB_PATH", "/data/app.db")
IMAGES = os.path.join(os.path.dirname(DB), "images")
MODELS = os.path.join(os.path.dirname(DB), "models")
os.makedirs(IMAGES, exist_ok=True)
os.makedirs(MODELS, exist_ok=True)

STATUSES = ("neu", "geplant", "gedruckt", "abholung", "abgeholt", "unterwegs", "zugestellt", "abgelehnt")
DEAL_OPEN = ("offer", "counter")   # Preis noch nicht abgemacht: nicht abbuchen, nicht drucken
NOTIFY_LEVELS = ("all", "done", "messages")   # alle Statuswechsel / nur Abschluss / keine Status-Mails; Nachrichten der Werkstatt kommen immer
DONE = ("gedruckt", "abholung", "abgeholt", "unterwegs", "zugestellt", "abgelehnt")
PRINTED = ("gedruckt", "abholung", "abgeholt", "unterwegs", "zugestellt")   # fertig gedruckt, ob abgeholt oder verschickt
MAX_OPEN = 50                      # Standard: offene Aufträge (neu/geplant) pro Freund, einstellbar in Einstellungen → Werkstatt
MAX_STORAGE = 500 * 1024 * 1024    # Speicher für 3D-Dateien pro Freund
INVITE_DAYS = 7
INVITE_LEN = 8
INVITE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"   # ohne Verwechsler 0/o, 1/l/i
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
TIME_RE = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")   # wie DATE_RE nur ASCII-Ziffern (\d erlaubt auch andere Schriften)
WINDOW_DAYS = 120   # Abholzeiten höchstens so viele Tage im Voraus


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript("""
        CREATE TABLE IF NOT EXISTS links (id INTEGER PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            pw TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created TEXT);
        CREATE TABLE IF NOT EXISTS invites (token TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
            used_by INTEGER);
        CREATE TABLE IF NOT EXISTS resets (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
            created TEXT DEFAULT CURRENT_TIMESTAMP, used INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS status_log (link_id INTEGER NOT NULL, status TEXT NOT NULL, at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS filaments (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE);
        CREATE TABLE IF NOT EXISTS colors (id INTEGER PRIMARY KEY, name TEXT NOT NULL, hex TEXT NOT NULL,
            filament_id INTEGER NOT NULL REFERENCES filaments(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS bambuddy_exclusions (filament TEXT NOT NULL, color TEXT NOT NULL,
            PRIMARY KEY (filament, color));
        CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL,
            user_id INTEGER, text TEXT NOT NULL, at TEXT NOT NULL);   -- user_id NULL = Werkstatt
        CREATE TABLE IF NOT EXISTS windows (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL,
            day TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, chosen INTEGER NOT NULL DEFAULT 0);   -- Abholzeiten
        CREATE TABLE IF NOT EXISTS note_log (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL, user_id INTEGER,
            old TEXT, new TEXT, at TEXT NOT NULL);   -- Verlauf des gemeinsamen Hinweises, user_id NULL = Werkstatt
        CREATE TABLE IF NOT EXISTS api_tokens (id INTEGER PRIMARY KEY, name TEXT NOT NULL, hash TEXT NOT NULL UNIQUE,
            scopes TEXT NOT NULL, created TEXT NOT NULL, last_used TEXT, active INTEGER NOT NULL DEFAULT 1);   -- nur der Hash, nie der Token
        CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL, filament TEXT NOT NULL,
            color TEXT, grams REAL NOT NULL, failed INTEGER NOT NULL DEFAULT 0, at TEXT);
            -- gemessener Verbrauch eines Auftrags (API), ersetzt die Schätzung; failed = 1: Fehldruck, zählt nur für Statistik und API
        CREATE TABLE IF NOT EXISTS webhook_queue (id INTEGER PRIMARY KEY, event TEXT NOT NULL, body TEXT NOT NULL,
            created TEXT NOT NULL, tries INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL,
            state TEXT NOT NULL DEFAULT 'open', error TEXT);   -- Webhook-Nachrichten; state: open, sent, dead (aufgegeben)
        CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, amount REAL NOT NULL,
            link_id INTEGER, note TEXT, at TEXT NOT NULL);   -- Guthaben-Konto: Summe der Beträge = Kontostand
        CREATE TABLE IF NOT EXISTS push_subs (endpoint TEXT PRIMARY KEY, user_id INTEGER, p256dh TEXT NOT NULL,
            auth TEXT NOT NULL);   -- Web Push: ein Gerät je Zeile, user_id NULL = Werkstatt
        CREATE TABLE IF NOT EXISTS maintenance (id INTEGER PRIMARY KEY, printer TEXT NOT NULL, task TEXT NOT NULL,
            days INTEGER NOT NULL, last TEXT NOT NULL, reminded INTEGER NOT NULL DEFAULT 0,
            muted INTEGER NOT NULL DEFAULT 0);   -- Wartung; last: JJJJ-MM-TT, muted: keine Erinnerung
        CREATE TABLE IF NOT EXISTS maintenance_log (id INTEGER PRIMARY KEY, printer TEXT NOT NULL, task TEXT NOT NULL,
            done TEXT NOT NULL, note TEXT);   -- Verlauf; Namen kopiert, damit er das Löschen einer Aufgabe übersteht
    """)
    con.execute("PRAGMA foreign_keys = ON")
    if "created" in {r["name"] for r in con.execute("PRAGMA table_info(push_subs)")}:
        # Fork-Fassung vor 1.19.0 (id, label, created) → Upstream-Form; die Geräte bleiben angemeldet
        con.execute("ALTER TABLE push_subs RENAME TO push_subs_fork")
        con.execute("CREATE TABLE push_subs (endpoint TEXT PRIMARY KEY, user_id INTEGER, p256dh TEXT NOT NULL, auth TEXT NOT NULL)")
        con.execute("INSERT OR IGNORE INTO push_subs SELECT endpoint, user_id, p256dh, auth FROM push_subs_fork ORDER BY id")
        con.execute("DROP TABLE push_subs_fork")
    ucols = {r["name"] for r in con.execute("PRAGMA table_info(usage)")}
    for col, typ in (("failed", "INTEGER NOT NULL DEFAULT 0"), ("at", "TEXT")):   # Tabelle aus der ersten API-Fassung (1.20)
        if col not in ucols:
            con.execute(f"ALTER TABLE usage ADD COLUMN {col} {typ}")
    ccols = {r["name"] for r in con.execute("PRAGMA table_info(colors)")}
    if "empty" not in ccols:
        con.execute("ALTER TABLE colors ADD COLUMN empty INTEGER NOT NULL DEFAULT 0")   # 1 = laut Spoolman aufgebraucht
    if "spoolman_has_stock" not in ccols:
        con.execute("ALTER TABLE colors ADD COLUMN spoolman_has_stock INTEGER NOT NULL DEFAULT 0")
    if "spoolman_id" not in ccols:   # Spoolman-Filament-ID: Umbenennen ohne Doppelte, Entferntes ausblenden
        con.execute("ALTER TABLE colors ADD COLUMN spoolman_id INTEGER")
    if "bambuddy_owned" not in ccols:
        con.execute("ALTER TABLE colors ADD COLUMN bambuddy_owned INTEGER NOT NULL DEFAULT 0")
    if "bambuddy_stock" not in ccols:
        con.execute("ALTER TABLE colors ADD COLUMN bambuddy_stock TEXT")
    if "email" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN email TEXT")   # freiwillig, für Status-Mails
    if "notify_level" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN notify_level TEXT NOT NULL DEFAULT 'all'")   # welche Status-Mails: all/done/messages
    for col in ("ntfy_topic", "apprise_url"):   # weitere Wege, auf denen ein Freund Meldungen bekommt
        if col not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
            con.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
    if "lang" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN lang TEXT")    # de/en/fr: Oberfläche und Status-Mails
    if "mute" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN mute INTEGER NOT NULL DEFAULT 0")   # 1 = Mails pausiert
    if "session_version" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0")
    if "oidc" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN oidc TEXT")   # „Aussteller|sub“ des verknüpften SSO-Kontos
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_oidc ON users (oidc)")
    if "prepay" not in {r["name"] for r in con.execute("PRAGMA table_info(users)")}:
        con.execute("ALTER TABLE users ADD COLUMN prepay INTEGER NOT NULL DEFAULT 0")   # 1 = zahlt vorab (siehe pay_mode)
    fcols = {r["name"] for r in con.execute("PRAGMA table_info(filaments)")}
    for col in ("density", "price_kg"):   # g/cm³ und €/kg für die Kostenschätzung
        if col not in fcols:
            con.execute(f"ALTER TABLE filaments ADD COLUMN {col} REAL")
    if "bambuddy_price" not in fcols:
        con.execute("ALTER TABLE filaments ADD COLUMN bambuddy_price INTEGER NOT NULL DEFAULT 0")
    if "bambuddy_price_currency" not in fcols:
        con.execute("ALTER TABLE filaments ADD COLUMN bambuddy_price_currency TEXT")
    cols = {r["name"] for r in con.execute("PRAGMA table_info(links)")}
    # Jede Zeile in links ist ein Auftrag; id = Auftragsnummer. url = '' bei Dateien.
    # user_id NULL = vom Administrator selbst angelegt.
    # filament/color/color_hex: Auswahl als Text mitgespeichert, damit sie nach Löschen der Farbe erhalten bleibt.
    # archived: Zeitpunkt der Archivierung; NULL = in der Warteschlange; '' = von Hand zurückgeholt (bleibt draußen).
    for col, typ in (("site", "TEXT"), ("image", "TEXT"), ("file", "TEXT"), ("file_name", "TEXT"),
                     ("created", "TEXT"), ("user_id", "INTEGER"), ("status", "TEXT NOT NULL DEFAULT 'neu'"),
                     ("size", "INTEGER NOT NULL DEFAULT 0"), ("filament", "TEXT"), ("color", "TEXT"),
                     ("color_hex", "TEXT"), ("dims", "TEXT"), ("reason", "TEXT"), ("volume", "REAL"),
                     ("qty", "INTEGER NOT NULL DEFAULT 1"), ("successor", "INTEGER"), ("archived", "TEXT"),
                     ("note", "TEXT"), ("photo", "TEXT"), ("price", "REAL"), ("paid", "INTEGER NOT NULL DEFAULT 0"),
                     ("deal", "TEXT"), ("tracking", "TEXT"), ("print_file", "TEXT"), ("print_minutes", "INTEGER"),
                     ("video", "TEXT"), ("print_slots", "TEXT"),
                     ("gcode", "TEXT"), ("gcode_name", "TEXT"), ("gcode_tools", "TEXT"),
                     ("requestor_note", "TEXT"), ("print_state", "TEXT"), ("print_state_at", "TEXT"), ("print_note", "TEXT")):
        # note: interne Notiz; photo: Bild vom fertigen Druck; video: Zeitraffer-MP4; print_slots: zuletzt gesendete CFS-Fächer
        # price: festgehaltener Preis in €, NULL = wird berechnet
        # paid: 1 = bezahlt (Haken der Werkstatt oder vom Guthaben abgebucht)
        # tracking: Sendungsnummer oder Verfolgungs-Link, wird mit der Mail „Unterwegs“ verschickt
        # print_file: Dateiname des zuletzt an den Drucker gesendeten G-codes
        # gcode/gcode_name/gcode_tools: früher der eine hinterlegte G-code, jetzt Tabelle gcodes (nur noch für die Übernahme)
        # print_minutes: überschriebene Druckzeit in Minuten für die Kostenschätzung
        # deal: Preis aushandeln – 'offer' = Angebot der Werkstatt, 'counter' = Gegenvorschlag des Freundes, 'agreed' = angenommen
        # requestor_note: Anmerkungen des Auftraggebers
        # print_state: 'druckt' oder 'fehlgeschlagen' (nur über die API gemeldet), print_state_at: seit wann, print_note: Grund
        if col not in cols:
            con.execute(f"ALTER TABLE links ADD COLUMN {col} {typ}")
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'parts'").fetchone():
        # 3D-Dateien eines Auftrags. links.file/file_name/size/volume/dims fassen sie zusammen (siehe sync_parts).
        con.execute("CREATE TABLE IF NOT EXISTS parts (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL, file TEXT NOT NULL, "
                    "file_name TEXT, size INTEGER NOT NULL DEFAULT 0, volume REAL, dims TEXT, priced INTEGER NOT NULL DEFAULT 1)")
        con.execute("INSERT INTO parts (link_id, file, file_name, size, volume, dims) "
                    "SELECT id, file, file_name, size, volume, dims FROM links WHERE file IS NOT NULL "
                    "AND id NOT IN (SELECT link_id FROM parts)")
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'gcodes'").fetchone():
        # Geslicte G-code-Dateien eines Auftrags (z. B. eine je Druckplatte), jede mit eigener CFS-Zuordnung.
        # file: Datei unter models/, name: Originalname, tools: Werkzeuge als JSON, slots: zuletzt gesendete Fächer
        # ('1=1D,2=ext'), sent: Zeitpunkt des letzten Sendens. Löst links.gcode/gcode_name/gcode_tools ab
        # (die Spalten bleiben, werden aber nicht mehr gelesen).
        con.execute("CREATE TABLE IF NOT EXISTS gcodes (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL, "
                    "file TEXT NOT NULL, name TEXT, tools TEXT, slots TEXT, sent TEXT)")
        con.execute("INSERT INTO gcodes (link_id, file, name, tools, slots) "
                    "SELECT id, gcode, gcode_name, gcode_tools, print_slots FROM links WHERE gcode IS NOT NULL "
                    "AND id NOT IN (SELECT link_id FROM gcodes)")
    # printed: Zeitpunkt „gedruckt“; NULL = offen; '' = von Hand zurückgenommen (der Drucker hakt dann nicht neu ab)
    if "printed" not in {r[1] for r in con.execute("PRAGMA table_info(gcodes)")}:
        con.execute("ALTER TABLE gcodes ADD COLUMN printed TEXT")
    return con


def parts_of(con, link_id):
    return con.execute("SELECT * FROM parts WHERE link_id = ? ORDER BY id", (link_id,)).fetchall()


def gcodes_of(con, link_id):
    """Hinterlegte G-code-Dateien des Auftrags; tools ist schon als Liste ausgepackt."""
    rows = con.execute("SELECT * FROM gcodes WHERE link_id = ? ORDER BY id", (link_id,)).fetchall()
    return [dict(r, tools=json.loads(r["tools"] or "[]") or creality.filaments(b"")) for r in rows]


def add_part(con, link_id, m):
    cols = ("file", "file_name", "size", "volume", "dims")
    con.execute(f"INSERT INTO parts (link_id, {', '.join(cols)}) VALUES (?, ?, ?, ?, ?, ?)",
                (link_id, *[m.get(c) for c in cols]))


def sync_parts(con, link_id):
    """Zusammenfassung im Auftrag nachführen: erste Datei, Gesamtgröße, Volumen der angehakten Dateien.
    Fehlt einer angehakten Datei das Volumen, gibt es keine Summe (lieber kein Preis als ein zu niedriger)."""
    parts = parts_of(con, link_id)
    first = parts[0] if parts else None
    vols = [p["volume"] for p in parts if p["priced"]]
    volume = sum(vols) if vols and all(vols) else (None if any(v is None for v in vols) else 0)
    con.execute("UPDATE links SET file = ?, file_name = ?, size = ?, volume = ?, dims = ? WHERE id = ?",
                (first and first["file"], first and first["file_name"], sum(p["size"] for p in parts), volume,
                 first["dims"] if len(parts) == 1 else None, link_id))


def now(con):
    return con.execute("SELECT strftime('%d.%m.%Y %H:%M', 'now', 'localtime')").fetchone()[0]


ARCHIVE_DAYS = 14   # Standard: gedruckte und abgelehnte Aufträge nach 14 Tagen ins Archiv


def iso(col):
    """SQL: 'TT.MM.JJJJ HH:MM' (so speichert now() Zeitpunkte) → 'JJJJ-MM-TT', damit SQLite Daten vergleichen kann."""
    return f"substr({col}, 7, 4) || '-' || substr({col}, 4, 2) || '-' || substr({col}, 1, 2)"


def auto_archive(con):
    """Erledigte Aufträge (gedruckt/abgelehnt) wandern nach der Frist ins Archiv; 0 Tage = nur per Knopf.
    ponytail: läuft beim Aufruf der Warteschlange statt per Zeitplan, für einen Freundeskreis schnell genug."""
    if days := int(setting(con, "archive_days", ARCHIVE_DAYS)):
        con.execute(f"UPDATE links SET archived = ? WHERE archived IS NULL AND status IN ('gedruckt', 'abgeholt', 'zugestellt', 'abgelehnt') "
                    f"AND (SELECT MAX({iso('at')}) FROM status_log WHERE link_id = links.id) "
                    "<= date('now', 'localtime', ?)", (now(con), f"-{days} days"))


def insert(con, **fields):
    fields["created"] = now(con)
    fields["user_id"] = None if g.admin else g.user["id"]
    cur = con.execute(f"INSERT INTO links ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                      tuple(fields.values()))
    log_status(con, cur.lastrowid, "neu")
    emit(con, "order.created", cur.lastrowid)
    if not fields.get("file"):   # mit Dateien bucht der Aufrufer ab, sobald die Teile eingetragen sind
        settle(con, cur.lastrowid)
    if not g.admin:
        notify_workshop(con, get_entry(con, cur.lastrowid))
    return cur.lastrowid


def log_status(con, link_id, status):
    con.execute("INSERT INTO status_log (link_id, status, at) VALUES (?, ?, ?)", (link_id, status, now(con)))


def flow(con, e):
    """Ablauf-Leiste: [(Name, Zeitpunkt, 'done'|'stop'|'off'), …]."""
    at = dict(con.execute("SELECT status, at FROM status_log WHERE link_id = ? ORDER BY rowid", (e["id"],)).fetchall())
    s = e["status"]
    steps = [(_("Eingereicht"), at.get("neu") or e["created"], "done")]
    if s == "abgelehnt":
        if "geplant" in at:
            steps.append((_("Geplant"), at["geplant"], "done"))
        return steps + [(_("Abgelehnt"), at.get("abgelehnt"), "stop")]
    steps.append((_("Geplant"), at.get("geplant"), "done" if s in ("geplant",) + PRINTED else "off"))
    steps.append((_("Gedruckt"), at.get("gedruckt"), "done" if s in PRINTED else "off"))
    if s in ("abholung", "abgeholt"):   # Abholen: Zeiten vorschlagen, Freund wählt, Werkstatt hakt ab
        steps.append((_("Abholung"), at.get("abholung"), "done"))
        steps.append((_("Abgeholt"), at.get("abgeholt"), "done" if s == "abgeholt" else "off"))
    elif s in ("unterwegs", "zugestellt"):   # Versand-Schritte nur, wenn der Auftrag verschickt wird
        steps.append((_("Unterwegs"), at.get("unterwegs"), "done"))
        steps.append((_("Zugestellt"), at.get("zugestellt"), "done" if s == "zugestellt" else "off"))
    return steps


def get_entry(con, link_id):
    """Auftrag laden; Freunde bekommen nur ihre eigenen (fremde sehen aus wie nicht vorhanden)."""
    row = con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
    if not row or (not g.admin and row["user_id"] != g.user["id"]):
        abort(404)
    return row


def queue_place(con, e):
    """Platz in der Warteschlange: Geplantes kommt vor Neuem, sonst der Reihe nach. None, wenn nicht offen.
    ponytail: ohne Prioritäten, die Werkstatt plant in der Reihenfolge, in der sie auf „Geplant“ setzt."""
    if e["status"] not in ("neu", "geplant") or e["archived"]:
        return None
    ahead = ("status = 'geplant' AND id < ?" if e["status"] == "geplant"
             else "(status = 'geplant' OR (status = 'neu' AND id < ?))")
    return 1 + con.execute(f"SELECT COUNT(*) FROM links WHERE COALESCE(archived, '') = '' AND {ahead}",
                           (e["id"],)).fetchone()[0]


def confined_path(folder, name):
    if not name or name in (".", "..") or "\0" in name or os.path.isabs(name):
        return None
    root = os.path.realpath(folder)
    path = os.path.normpath(os.path.join(root, name))
    target = os.path.realpath(path)
    # Pfad selbst und sein Ziel müssen im Ordner liegen (auch kein Link außerhalb, der hinein zeigt)
    if target != root and os.path.commonpath((root, target)) == root and os.path.commonpath((root, path)) == root:
        return path
    return None


def drop_confined(folder, name):
    path = confined_path(folder, name)
    if path and os.path.exists(path):
        os.remove(path)


def drop_image(name):
    drop_confined(IMAGES, name)


def download_name(name, fallback):
    return " ".join((name or "").split()) or " ".join((fallback or "").split()) or "download"




def save_image(con, link_id, data, ext):
    data, ext = shrink(data) or (data, ext)   # klein als WebP; nicht lesbar → Original behalten
    old = get_entry(con, link_id)["image"]
    name = f"{link_id}-{secrets.token_hex(4)}.{ext}"   # neuer Name: Browser zeigen nicht das alte Bild aus dem Cache
    with open(os.path.join(IMAGES, name), "wb") as f:
        f.write(data)
    if old and old != name:
        drop_image(old)
    con.execute("UPDATE links SET image = ? WHERE id = ?", (name, link_id))


RANDOM = "Random"   # pro Filament: Farbe nach Wahl der Werkstatt
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def text_setting(con, key):
    v = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return v[0] if v and v[0] else ""


def setting(con, key, default=0.0):
    return float(text_setting(con, key) or default)


def put_setting(con, key, value):
    con.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))


# Zugangsdaten für Link-Vorschauen: verschlüsselt (Fernet) in der Datenbank, Schlüssel abgeleitet aus SECRET_KEY.
# Eine Sicherung der Datenbank allein verrät sie nicht. Die .env hat Vorrang. Ändert sich SECRET_KEY, sind sie nicht mehr lesbar.
PREVIEW_KEYS = ("THINGIVERSE_TOKEN", "CULTS3D_USER", "CULTS3D_KEY")
_fernet = Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"pleaseprintit/secrets/v1:" + app.secret_key.encode()).digest()))


def secret_state(con, name):
    """→ (wert, zustand) mit zustand "env" | "db" | "broken" | ""."""
    if v := os.environ.get(name):
        return v, "env"
    raw = text_setting(con, "secret:" + name)
    if not raw:
        return "", ""
    try:
        return _fernet.decrypt(raw.encode()).decode(), "db"
    except InvalidToken:
        app.logger.warning("Gespeicherter Zugang %s nicht lesbar (SECRET_KEY geändert?)", name)
        return "", "broken"


def put_secret(con, name, value):
    put_setting(con, "secret:" + name, _fernet.encrypt(value.encode()).decode() if value else "")


def preview_creds_now():
    with db() as con:
        return preview_creds(con)


def preview_creds(con):
    return {**{k: secret_state(con, k)[0] for k in PREVIEW_KEYS}, "makerworld": bool(text_setting(con, "makerworld_api"))}


# Filament-Sorten zur Auswahl (kein Freitext) mit typischer Dichte in g/cm³ als Startwert für die Kostenschätzung
FILAMENT_TYPES = {"PLA": 1.24, "PLA+": 1.24, "PLA Silk": 1.24, "PLA Matt": 1.24, "PLA-CF": 1.29, "PETG": 1.27,
                  "PETG-CF": 1.30, "ABS": 1.04, "ASA": 1.07, "TPU": 1.21, "PA (Nylon)": 1.14, "PC": 1.20,
                  "HIPS": 1.04, "PVA": 1.23}
FILL = 50   # Standard: Druckteil wiegt etwa die Hälfte eines Vollkörpers (Wände + Füllung)


def filament_price(f, currency):
    imported_currency = f["bambuddy_price_currency"]
    return f["price_kg"] if not imported_currency or imported_currency == currency else None


def estimate(con, e):
    """(Gramm, Preis oder None) für alle Stück aus Volumen, Filament-Dichte, Materialanteil und Preis;
    None ohne Volumen. Gibt es gemessenen Verbrauch (API), gilt er statt der Schätzung.
    ponytail: grobe Schätzung ohne Slicer; Stützen und Druckzeit fehlen."""
    if "id" in e.keys() and (used := usage_of(con, e["id"])):
        cur, prices = cur_code(con), []
        for u in used:
            f = con.execute("SELECT price_kg, bambuddy_price_currency FROM filaments WHERE name = ? COLLATE NOCASE", (u["filament"],)).fetchone()
            prices.append(filament_price(f, cur) if f else None)
        grams = sum(u["grams"] for u in used)
        return grams, (sum(u["grams"] * p for u, p in zip(used, prices)) / 1000 if all(prices) else None)
    if not e["volume"]:
        return None
    f = con.execute("SELECT density, price_kg, bambuddy_price_currency FROM filaments WHERE name = ?", (e["filament"] or "",)).fetchone()
    grams = (e["volume"] * ((f and f["density"]) or 1.24) * setting(con, "fill", FILL) / 100   # 1,24 = PLA
             * (e["qty"] or 1))
    price = filament_price(f, cur_code(con)) if f else None
    return grams, grams * price / 1000 if price else None


def usage_of(con, link_id, failed=0):
    """Gemessener Verbrauch eines Auftrags (Zeilen mit filament, color, grams); leer = nur geschätzt.
    failed=1: der Verbrauch der Fehldrucke, der dem Freund nie berechnet wird."""
    return con.execute("SELECT filament, color, grams FROM usage WHERE link_id = ? AND failed = ? ORDER BY id",
                       (link_id, failed)).fetchall()


def printed(con, user_id):
    """(Stück, Gramm, Euro oder None) aller gedruckten Aufträge einer Person – für „Für dich gedruckt“."""
    n, grams, eur = 0, 0.0, None
    for e in con.execute("SELECT * FROM links WHERE user_id = ? AND status IN ('gedruckt', 'abholung', 'abgeholt', 'unterwegs', 'zugestellt')", (user_id,)).fetchall():
        n += e["qty"] or 1
        if c := estimate(con, e):
            grams += c[0]
            if c[1] is not None:
                eur = (eur or 0) + c[1]
    return n, grams, eur


# --- Vorab zahlen: Preis, Bezahlt-Haken (Modus „order“) oder Guthaben-Konto (Modus „credit“) ----------------
# Die App wickelt kein Geld ab: Gezahlt wird außerhalb (bar, PayPal …), die Werkstatt bestätigt es nur.
MARKUP = 30   # Standard-Aufschlag in % auf die Filamentkosten für Strom, Verschleiß und Ausschuss


def pay_mode(con):
    """'' = aus, 'order' = Haken pro Auftrag, 'credit' = Guthaben pro Freund."""
    m = text_setting(con, "pay_mode")
    return m if m in ("order", "credit") else ""


def cost_with_markup(con, material_cost):
    return round(material_cost * (1 + setting(con, "pay_markup", MARKUP) / 100), 2)


def cost_estimate_mode(con):
    return "full" if text_setting(con, "cost_estimate") == "full" else "materials"


ADVANCED_PRICING = {
    "filament_surcharge": (20, 500),
    "power_watts": (0, 100_000),
    "energy_rate": (0, 1000),
    "labor_percent": (0, 100),
    "labor_rate": (0, 100_000),
    "upkeep_percent": (30, 500),
    "print_rate": (0, 100_000),
}


def price_calculation_mode(con):
    return "advanced" if text_setting(con, "price_calculation") == "advanced" else "simple"


def advanced_price_settings(con):
    return {key: setting(con, key, default) for key, (default, _maximum) in ADVANCED_PRICING.items()}


def print_time_text(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}" if minutes is not None else ""


def advanced_cost_estimate(material_cost, print_minutes, rates):
    rate = {key: Decimal(str(value)) for key, value in rates.items()}
    electricity_per_hour = rate["power_watts"] * rate["energy_rate"] / 1000
    labor_per_hour = rate["labor_percent"] * rate["labor_rate"] / 100
    if print_minutes is None and (electricity_per_hour or labor_per_hour):
        return None

    hours = Decimal(print_minutes or 0) / 60
    filament = Decimal(str(material_cost)) * (1 + rate["filament_surcharge"] / 100)
    labor = hours * labor_per_hour
    upkeep = (filament + labor) * rate["upkeep_percent"] / 100
    return sum(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
               for value in (filament, hours * electricity_per_hour, labor, upkeep))


def order_estimate_settings(con):
    mode = cost_estimate_mode(con)
    rates = advanced_price_settings(con) if mode == "full" and price_calculation_mode(con) == "advanced" else None
    return mode, rates


def order_cost_estimate(con, e, cost, mode, rates):
    """Displayed estimate, print duration, and whether missing duration prevents a full estimate."""
    shown_cost = cost[1] if cost else None
    print_minutes = e["print_minutes"]
    waiting_for_time = False
    if rates is not None:
        if print_minutes is None and cost and rates["print_rate"]:
            minutes = cost[0] * 60 / rates["print_rate"]
            if not isfinite(minutes):
                return None, None, False
            print_minutes = max(1, round(minutes))
        if shown_cost is not None:
            try:
                shown_cost = advanced_cost_estimate(shown_cost, print_minutes, rates)
            except InvalidOperation:  # A stored model volume can exceed the rounding range.
                return None, print_minutes, False
            waiting_for_time = shown_cost is None
    elif mode == "full" and shown_cost is not None:
        shown_cost = cost_with_markup(con, shown_cost)
    if shown_cost is not None and not isfinite(shown_cost):
        shown_cost = None
    return shown_cost, print_minutes, waiting_for_time


def price_of(con, e):
    """Preis in € (Filament + Aufschlag) oder None, wenn nicht berechenbar. Ein festgehaltener Preis gewinnt.
    ponytail: nur nach Gewicht, nicht nach Druckzeit – lange, leichte Teile sind zu billig."""
    if e["price"] is not None:
        return e["price"]
    if con.execute("SELECT 1 FROM parts WHERE link_id = ? AND priced AND file LIKE '%.step'", (e["id"],)).fetchone():   # STEP-Volumen misst der Browser des Freundes (manipulierbar): Preis legt die Werkstatt fest
        return None
    c = estimate(con, e)
    return cost_with_markup(con, c[1]) if c and c[1] is not None else None


def balance(con, uid):
    return round(con.execute("SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE user_id = ?", (uid,)).fetchone()[0], 2)


def ledger(con, uid, amount, link_id=None, note=None):
    con.execute("INSERT INTO ledger (user_id, amount, link_id, note, at) VALUES (?, ?, ?, ?, ?)",
                (uid, amount, link_id, note, now(con)))


def needs_pay(con, e):
    """Fehlt noch die Zahlung? Nur bei eingeschaltetem Modus und Freunden mit „Vorab zahlen“.
    Ohne berechenbaren Preis zählt es als offen, bis die Werkstatt einen Preis festlegt (0 = kostenlos)."""
    if not pay_mode(con) or e["paid"] or not e["user_id"]:
        return False
    u = con.execute("SELECT prepay FROM users WHERE id = ?", (e["user_id"],)).fetchone()
    p = price_of(con, e)
    return bool(u and u["prepay"]) and (p is None or p > 0)


def settle(con, link_id, statuses=("geplant",)):
    """Guthaben-Modus: den Preis vom Konto abbuchen, sobald die Werkstatt den Auftrag annimmt (Status „geplant“) und das Guthaben reicht.
    Beim Zuteilen eines Werkstatt-Auftrags gelten auch fertige Status (Issue #26)."""
    e = con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
    if pay_mode(con) != "credit" or e["status"] not in statuses or e["deal"] in DEAL_OPEN or not needs_pay(con, e):
        return
    p = price_of(con, e)
    if p is not None and balance(con, e["user_id"]) >= p:
        ledger(con, e["user_id"], -p, link_id, "Auftrag")
        con.execute("UPDATE links SET paid = 1, price = ? WHERE id = ?", (p, link_id))


def settle_all(con, uid):
    """Nach Aufladen oder Einschalten: offene Aufträge der Reihe nach bezahlen, solange das Guthaben reicht."""
    for (lid,) in con.execute("SELECT id FROM links WHERE user_id = ? AND status = 'geplant' "
                              "AND paid = 0 ORDER BY id", (uid,)).fetchall():
        settle(con, lid)


def refund(con, link_id):
    """Abgelehnt: vom Konto Abgebuchtes zurückbuchen. (Beim Haken-Modus erstattet die Werkstatt selbst.)"""
    held = -round(con.execute("SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE link_id = ?", (link_id,)).fetchone()[0], 2)
    if held > 0:
        uid = con.execute("SELECT user_id FROM links WHERE id = ?", (link_id,)).fetchone()[0]
        ledger(con, uid, held, link_id, "Rückerstattung")
        con.execute("UPDATE links SET paid = 0 WHERE id = ?", (link_id,))


def pay_info(con, e):
    """Zahlungsstand eines Auftrags für die Anzeige; None, wenn für diesen Auftrag nichts zu zahlen ist."""
    mode = pay_mode(con)
    if not mode or not e["user_id"]:
        return None
    u = con.execute("SELECT prepay FROM users WHERE id = ?", (e["user_id"],)).fetchone()
    if not (u and u["prepay"]):
        return None
    return {"mode": mode, "price": price_of(con, e), "paid": bool(e["paid"]), "needs": needs_pay(con, e),
            "balance": balance(con, e["user_id"]) if mode == "credit" else None}


def parse_at(s):
    """'TT.MM.JJJJ HH:MM' (so speichert now() Zeitpunkte) → datetime oder None."""
    try:
        return datetime.strptime(s, "%d.%m.%Y %H:%M")
    except (TypeError, ValueError):
        return None


def stats(con, user_id=None):
    """Zahlen für die Statistik: alle Aufträge (Werkstatt) oder nur die einer Person.
    ponytail: rechnet bei jedem Aufruf alles in Python durch; reicht für ein paar tausend Aufträge."""
    sql, args = ("SELECT * FROM links WHERE user_id = ?", (user_id,)) if user_id else ("SELECT * FROM links", ())
    rows = con.execute(sql, args).fetchall()
    logs = {}
    for lid, s, at in con.execute("SELECT link_id, status, at FROM status_log ORDER BY rowid"):
        logs.setdefault(lid, {})[s] = at   # letzter Eintrag je Status gewinnt
    per = defaultdict(lambda: {"in": 0, "out": 0, "g": 0.0, "eur": 0.0})   # (Jahr, Monat), nur mit Aufträgen
    total = {"orders": len(rows), "pieces": 0, "g": 0.0, "eur": None, "status": Counter(),
             "wasted": 0 if user_id else con.execute("SELECT COALESCE(SUM(grams), 0) FROM usage WHERE failed = 1").fetchone()[0]}
    waits, fil, col, reasons = [], Counter(), Counter(), Counter()
    for e in rows:
        at = logs.get(e["id"], {})
        start = parse_at(at.get("neu") or e["created"])
        total["status"][e["status"]] += 1
        if start:
            per[(start.year, start.month)]["in"] += 1
        if e["filament"]:
            fil[e["filament"]] += 1
            if e["color"] and e["color"] != RANDOM:
                col[(e["filament"], e["color"], e["color_hex"])] += 1
        if e["status"] == "abgelehnt":
            reasons[e["reason"] or ""] += 1
        if e["status"] not in PRINTED:
            continue
        done, c = parse_at(at.get("gedruckt") or at.get(e["status"])), estimate(con, e)
        total["pieces"] += e["qty"] or 1
        if c:
            total["g"] += c[0]
            if c[1] is not None:
                total["eur"] = (total["eur"] or 0) + c[1]
        if done and start:
            waits.append((done - start).total_seconds() / 86400)
        if done:
            p = per[(done.year, done.month)]
            p["out"] += 1
            if c:
                p["g"] += c[0]
                p["eur"] += c[1] or 0
    now, years, months = date.today().year, {}, []
    for (yr, mo), p in sorted(per.items()):   # frühere Jahre als Summe, das laufende Jahr nach Monaten
        if yr < now:
            sums = years.setdefault(yr, dict.fromkeys(p, 0))
            for k, v in p.items():
                sums[k] += v
        else:
            months.append((f"{mo:02d}/{yr}", p))
    top = max([max(p["in"], p["out"]) for _label, p in months] + [1])
    return {"total": total, "years": list(years.items()), "months": months, "top": top,
            "wait": sum(waits) / len(waits) if waits else None, "filaments": fil.most_common(5),
            "colors": col.most_common(5), "reasons": reasons.most_common()}


def bed(con):
    """Druckbereich (x, y, z) in mm; 0 = keine Grenze."""
    return tuple(setting(con, k) for k in ("bed_x", "bed_y", "bed_z"))


def filament_options(con, empty=None):
    """[(filament, [(wert, farbname, hex, niedriger Bestand), …]), …]; Random immer zuerst."""
    out = []
    for f in con.execute("SELECT * FROM filaments ORDER BY name").fetchall():
        colors = con.execute("SELECT * FROM colors WHERE filament_id = ? AND (empty = 0 OR ?) "
                             "AND bambuddy_stock IS NOT 'shadowed' "
                             "AND (bambuddy_stock IS NOT 'missing' OR spoolman_has_stock) ORDER BY name",
                             (f["id"], g.admin if empty is None else empty)).fetchall()
        out.append((f, [(f"r:{f['id']}", RANDOM, None, False)] +
                    [(f"c:{c['id']}", c["name"], c["hex"], c["bambuddy_stock"] == "low" and not c["empty"]) for c in colors]))
    return out


def parse_id(value):
    """Dezimale SQLite-ID oder None bei ungültiger oder zu großer Zahl."""
    if not value.isdecimal():
        return None
    try:
        number = int(value)
    except ValueError:
        return None
    return number if number <= 2 ** 63 - 1 else None


def parse_choice(con, value):
    """Auswahl 'c:<farbe>' oder 'r:<filament>' → (filament, farbe, hex). None, wenn ungültig."""
    kind_, _sep, ident = (value or "").partition(":")
    ident = parse_id(ident)
    if ident is None:
        return None
    if kind_ == "c":
        r = con.execute("SELECT f.name AS f, c.name AS c, c.hex FROM colors c JOIN filaments f ON f.id = c.filament_id "
                        "WHERE c.id = ? AND (c.empty = 0 OR ?) AND c.bambuddy_stock IS NOT 'shadowed' "
                        "AND (c.bambuddy_stock IS NOT 'missing' OR c.spoolman_has_stock)", (int(ident), g.admin)).fetchone()
        return (r["f"], r["c"], r["hex"]) if r else None
    if kind_ == "r":
        r = con.execute("SELECT name FROM filaments WHERE id = ?", (int(ident),)).fetchone()
        return (r["name"], RANDOM, None) if r else None
    return None


MAX_QTY = 50
MAX_PARTS = 20   # 3D-Dateien pro Auftrag


def parse_qty(form):
    """Stückzahl 1–MAX_QTY; Unsinn wird zu 1."""
    v = form.get("qty", "1").strip()
    try:
        return min(max(int(v), 1), MAX_QTY) if v.isdecimal() else 1
    except ValueError:
        return 1


def parse_dims(form):
    """Vom Browser gemessene Maße (x, y, z) oder None."""
    try:
        d = tuple(float(form.get(k, "")) for k in ("dims_x", "dims_y", "dims_z"))
    except ValueError:
        return None
    return d if all(0 < v < 100_000 for v in d) else None


def fmt_dims(d):
    return " × ".join(f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",") for v in d)


def domain(url):
    host = urlparse(url).hostname or ""
    return host.removeprefix("www.")


def kind(row):
    return row["file"].rsplit(".", 1)[1] if row["file"] else None


def limit_error(con, new_bytes=0):
    """Fehlertext, wenn ein Freund sein Kontingent überschreitet, sonst None."""
    if g.admin:
        return None
    uid = g.user["id"]
    open_count, used = con.execute(
        "SELECT SUM(status IN ('neu', 'geplant')), COALESCE(SUM(size), 0) FROM links WHERE user_id = ?",
        (uid,)).fetchone()
    limit = 10 if DEMO else int(setting(con, "max_open", MAX_OPEN)) or MAX_OPEN   # 0/leer = Standard
    if (open_count or 0) >= limit:
        return _("Du hast schon {n} offene Aufträge. Warte, bis welche gedruckt sind.", n=limit)
    if used + new_bytes > MAX_STORAGE:
        return _("Dein Speicherplatz ({mb} MB) ist voll.", mb=MAX_STORAGE // 1024 // 1024)
    return None


MAX_FILAMENT_PRICE = 1_000_000
MAX_VOLUME = 1_000_000   # cm³ = 1 m³; mehr kann kein Hobbydrucker


# --- Anmeldung und Rechte -------------------------------------------------

PUBLIC = {"oidc_login", "oidc_callback", "index", "login", "static", "invite", "help_page", "legal", "robots", "forgot", "reset", "set_lang", "slicer_file", "service_worker"}
PAGES = {"entry", "new", "profile", "users", "settings", "stats_page", "maintenance_page"}   # ohne Anmeldung → Login, danach zurück
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ADMIN_ONLY = {"save_previews", "save_currency", "save_cost_estimate", "save_print_time", "save_look", "set_status", "propose_windows", "attach_model", "price_parts", "delete_part", "users", "create_invite", "toggle_user", "settings", "save_bed",
              "add_filament", "delete_filament", "add_color", "delete_color", "save_filament_price",
              "save_legal", "save_help", "create_reset", "archive", "stats_page", "save_tip", "save_slicers", "save_notify", "save_ntfy", "test_ntfy", "save_webpush", "test_webpush",
              "save_printer", "test_printer", "start_print", "create_api_token", "revoke_api_token",
              "save_webhook", "new_webhook_secret", "test_webhook",
              "save_bambuddy", "save_bambuddy_sync", "import_bambuddy", "save_spoolman", "save_spoolman_sync", "import_spoolman", "download_backup", "restore_backup", "assign_order", "save_gcode", "delete_gcode", "download_gcode", "mark_gcode", "save_note", "save_photo", "maintenance_page", "add_maintenance", "preset_maintenance", "done_maintenance", "edit_maintenance", "delete_maintenance", "mute_maintenance", "delete_printer_tasks", "set_price", "set_paid", "toggle_prepay", "add_credit", "save_pay"}
# Ablehnungsgründe: kurz für die Werkstatt (wird gespeichert) → ausformuliert für den Freund (Seite + Mail)
REASONS = {
    "Zu komplex": "Das Modell ist für meinen Drucker leider zu komplex – zum Beispiel wegen vieler Stützstrukturen "
                  "oder sehr feiner Details.",
    "Druckdauer zu lang": "Der Druck würde sehr lange dauern und den Drucker zu lange blockieren. "
                          "Vielleicht klappt es mit einer kleineren Version?",
    "Zu groß für den Drucker": "Das Modell ist größer als mein Druckbereich. Wenn es sich verkleinern oder in Teile "
                               "zerlegen lässt, versuch es gern noch einmal.",
    "Filament nicht vorrätig": "Das gewünschte Filament habe ich gerade nicht da. Magst du eine andere Farbe oder "
                               "ein anderes Material wählen?",
    "Material zu teuer": "Das Material für diesen Druck wäre leider zu teuer. Lass uns kurz sprechen, ob es eine "
                         "günstigere Lösung gibt.",
    "Modell fehlerhaft": "Die Datei hat Fehler (zum Beispiel Löcher im Modell) und lässt sich so nicht sauber drucken. "
                         "Hast du vielleicht eine andere Version?",
}


def reason_text(reason):
    """Was der Freund liest: Vorlage ausformuliert (übersetzt), Freitext unverändert."""
    return _(REASONS[reason]) if reason in REASONS else reason


def reason_short(reason):
    """Kurzform für die Werkstatt; gespeichert wird immer der deutsche Schlüssel."""
    return _(reason) if reason in REASONS else reason


# --- Sprache: Konto > Cookie > Browser > Deutsch ---------------------------------

def _(text, /, **kw):
    return i18n.t(g.get("lang", i18n.DEFAULT), text, **kw)


def pick_lang():
    if g.user and g.user["lang"] in i18n.LANGS:
        return g.user["lang"]
    if request.cookies.get("lang") in i18n.LANGS:
        return request.cookies["lang"]
    return request.accept_languages.best_match(list(i18n.LANGS)) or i18n.DEFAULT


class in_lang:
    """Kurz in einer anderen Sprache rendern, z. B. eine Mail für den Empfänger."""
    def __init__(self, lang):
        self.lang = lang if lang in i18n.LANGS else i18n.DEFAULT

    def __enter__(self):
        self.old, g.lang = g.get("lang"), self.lang

    def __exit__(self, *exc):
        g.lang = self.old


def saved_slot(row, tool, column="print_slots"):
    """Zuletzt gesendetes Fach für dieses Werkzeug, sonst leer (Auftrag: print_slots, G-code-Datei: slots)."""
    raw = row[column] if row else ""
    for part in (raw or "").split(","):
        key, _, slot = part.partition("=")
        if key == str(tool) and slot:
            return slot
    return ""


def slot_text(chosen):
    """{1: '1D', 2: 'ext'} → '1=1D,2=ext'."""
    return ",".join(f"{tool}={chosen[tool]}" for tool in sorted(chosen))


def status_label(s):
    return _(s.capitalize())


def color_name(name):
    return _("Random") if name == RANDOM else name


def num(v, digits=1):
    """Zahl mit dem Dezimalzeichen der Sprache (Englisch Punkt, sonst Komma)."""
    return dec(f"{v:.{digits}f}".replace(".", ","))


def dec(text):
    return (text or "").replace(",", ".") if g.get("lang") == "en" else text


def form_num(name, lo, hi, msg=None, digits=2):
    """Zahl aus dem Formular (Komma oder Punkt), auf lo…hi begrenzt und gerundet. Leer = None, keine Zahl = Fehlerseite."""
    v = request.form.get(name, "").strip().replace(",", ".")
    try:
        if not v:
            return None
        number = float(v)
        if not isfinite(number):
            raise ValueError
        return round(min(max(number, lo), hi), digits)
    except ValueError:
        abort(400, msg or _("Bitte eine Zahl eingeben."))


CURRENCIES = ("EUR", "USD", "GBP", "CHF", "CAD", "AUD", "SEK", "NOK", "DKK", "PLN", "CZK", "SAR")


def workshop_currency(con):
    c = text_setting(con, "currency")
    return c if c in CURRENCIES else "EUR"


def cur_code(con=None):
    if con is not None and not has_request_context():
        return workshop_currency(con)
    if "cur" not in g:
        if con is not None:
            g.cur = workshop_currency(con)
        else:
            with db() as lookup:
                g.cur = workshop_currency(lookup)
    return g.cur


def cur():
    """Währung der Werkstatt (Einstellungen → Werkstatt). EUR zeigt weiter „€“, alle anderen ihr Kürzel (USD, GBP …)."""
    return "€" if cur_code() == "EUR" else g.cur


def money(v):
    c = cur()
    if g.get("lang") == "en":
        return f"{c}{v:.2f}" if c == "€" else f"{c} {v:.2f}"
    return f"{num(v, 2)} {c}"


@app.post("/lang")
def set_lang():
    lang = request.form.get("lang")
    r = redirect(safe_next())
    if lang in i18n.LANGS:
        r.set_cookie("lang", lang, max_age=365 * 24 * 3600, samesite="Lax", httponly=True,
                     secure=app.config["SESSION_COOKIE_SECURE"])
        if g.user:
            with db() as con:
                con.execute("UPDATE users SET lang = ? WHERE id = ?", (lang, g.user["id"]))
    return r


def same(a, b):
    return hmac.compare_digest(a.encode(), b.encode())


@app.before_request
def load_user():
    g.nonce = secrets.token_urlsafe(16)
    if not _hook["booted"]:   # nach einem Neustart offene Webhook-Meldungen weiter zustellen
        _hook["booted"] = True
        with db() as con:
            if con.execute("SELECT 1 FROM webhook_queue WHERE state = 'open'").fetchone():
                start_webhook_worker()
            if con.execute("SELECT 1 FROM maintenance").fetchone():
                start_maintenance_worker()
    if request.path.startswith("/api/v1/"):
        return api_gate()
    g.user = None
    oidc = session.get("oidc")
    if not LOCAL_LOGIN and not oidc and (session.get("uid") or session.get("admin")):
        session.clear()
    if (oidc and OIDC_GROUP_MAPPING is not None and request.endpoint not in {"oidc_login", "oidc_callback", "static"}
            and time.time() - session.get("oidc_auth_time", 0) >= OIDC_AUTH_MAX_AGE):
        session.clear()
        oidc = None
    if uid := session.get("uid"):
        with db() as con:
            g.user = con.execute("SELECT * FROM users WHERE id = ? AND active = 1", (uid,)).fetchone()
            if (session.get("epoch", "") != text_setting(con, "session_epoch")
                    or (g.user and session.get("user_version", 0) != g.user["session_version"])):
                g.user = None   # Stand wurde zurückgespielt: dieselbe ID kann jetzt jemand anderem gehören
        if not g.user or (oidc and (not OIDC_ISSUER or g.user["oidc"] != oidc)):
            session.clear()
            g.user = None
    g.admin = bool(session.get("admin"))
    g.lang = pick_lang()
    if DEMO and request.method == "POST" and request.endpoint not in DEMO_POST:
        abort(403, _("In der Demo gesperrt."))
    if not LOCAL_LOGIN and (request.endpoint in {"login", "forgot", "reset", "create_reset", "oidc_unlink"}
                            or (request.endpoint == "invite" and request.method == "POST")):
        abort(403)
    if request.endpoint not in PUBLIC and not (g.admin or g.user):
        if request.method == "GET" and request.endpoint in PAGES:   # z. B. Link aus einer Status-Mail
            return redirect(url_for("index", next=request.full_path.rstrip("?")))
        abort(403)
    if request.endpoint in ADMIN_ONLY and not g.admin:
        abort(403)
    if request.method == "POST" and not app.config.get("CSRF_OFF"):   # auch anonym: Einladung, Reset und Anmeldung melden an
        sent = request.form.get("_csrf") or request.headers.get("X-CSRF", "")
        token = session.get("csrf", "")
        if not sent or not token or not same(sent, token):
            abort(400, _("Die Seite ist veraltet. Bitte neu laden und noch einmal versuchen."))
    if request.method == "POST" and request.endpoint not in SLOW:
        WRITE.acquire()
        g.locked = True


# Mehrere Anfragen laufen gleichzeitig (gunicorn --threads), Änderungen aber nacheinander: So kann nichts doppelt
# eingelöst oder abgebucht werden. SLOW wartet auf fremde Server und sperrt selbst nur beim Speichern.
# ponytail: ein Schloss für alles, gilt nur in EINEM Prozess (nie --workers > 1); feiner sperren, falls es je staut.
WRITE = threading.RLock()
SLOW = {"create_order", "api_create_order", "test_mail", "test_ntfy", "test_webpush", "test_push", "import_bambuddy", "import_spoolman", "test_printer", "start_print", "save_gcode"}


@app.teardown_request
def unlock(_exc):
    if g.pop("locked", False):
        WRITE.release()


FORM_POST = re.compile(r"<form\b[^>]*\bmethod=[\"']?post[\"']?[^>]*>", re.I)


@app.after_request
def add_csrf(r):
    """Schutz vor fremden Seiten, die in deinem Namen Formulare abschicken: jedes POST-Formular bekommt den Token der Sitzung."""
    if r.mimetype == "text/html" and not r.direct_passthrough:
        tok = session.setdefault("csrf", secrets.token_urlsafe(24))
        html = FORM_POST.sub(lambda m: f'{m[0]}<input type="hidden" name="_csrf" value="{tok}">', r.get_data(as_text=True))
        r.set_data(html.replace("</head>", f'<meta name="csrf" content="{tok}"></head>', 1))
    return r


@app.after_request
def security_headers(r):
    # Nur eigene Skripte (plus das eine Inline-Importmap mit Nonce) – bremst eingeschleusten Code aus
    r.headers["Content-Security-Policy"] = (
        f"default-src 'self'; script-src 'self' 'nonce-{g.get('nonce', '')}'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
    if request.path.startswith("/static/occt/"):
        # STEP-Leser: läuft nur im Web Worker (eigene Regel aus diesem Header, kein Zugriff auf die Seite)
        # und braucht WebAssembly plus eval (embind). Die Seiten selbst bleiben ohne eval.
        r.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self' 'unsafe-eval' 'wasm-unsafe-eval'; "
                                                "object-src 'none'; base-uri 'none'")
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "same-origin"
    r.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
    # Das Symbol der Push-Nachricht (ntfy_message) lädt auch die ntfy-Web-App von fremder Herkunft
    r.headers["Cross-Origin-Resource-Policy"] = "cross-origin" if request.path == "/static/icon-192.png" else "same-origin"
    r.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
    if app.config["SESSION_COOKIE_SECURE"]:
        r.headers["Strict-Transport-Security"] = "max-age=31536000"   # Browser nutzen nur noch HTTPS
    return r


# Aussehen der Seite: neun Entwürfe (nur CSS, siehe static/style.css), einstellbar unter Einstellungen → Werkstatt
DESIGNS = ("werkstatt", "wald", "blueprint", "glas", "aurora", "panel", "terminal", "zeitung", "pop")
SHOP_NAME_MAX = 40


def look():
    with db() as con:
        d = text_setting(con, "design")
        return (d if d in DESIGNS else DESIGNS[0]), text_setting(con, "shop_name")

# Optik der Mails je Design (immer hell; die Farben stehen fest im HTML, Mail-Programme laden kein CSS und kennen keine Variablen).
# acc = Knöpfe, Streifen, Links; logo = Farbe des Logos; dash = gestrichelte Linien und offene Schritte; bw = Rahmenstärke in px.
_SANS = "'Bahnschrift','Segoe UI',Roboto,Helvetica,Arial,sans-serif"
_SERIF = "Georgia,'Iowan Old Style','Times New Roman',serif"
_MONO = "Consolas,'SF Mono',Menlo,monospace"
_L = dict(ink="#17181a", ink2="#565a61", ink3="#7c8087", card="#ffffff", font=_SANS, head=_SANS, mono=_MONO, r=14, rb=7, bw=1)
MAIL_LOOK = {k: {**_L, **v} for k, v in {
    "werkstatt": dict(acc="#c2410c", logo="#e8620f", paper="#f5f3ef", line="#e2ddd4", dash="#cfc8bc", soft="#fdebdd"),
    "wald": dict(acc="#1f6b3f", logo="#2f7d4f", paper="#f3f4ee", line="#dcdfd0", dash="#c5cab5", soft="#e1f0e6", head=_SERIF, r=20, rb=10),
    "blueprint": dict(acc="#1d4ed8", logo="#1d5fd1", paper="#eef2f8", line="#d3dbe8", dash="#b9c5d8", soft="#e0e9ff", head=_MONO, r=3, rb=2),
    "glas": dict(acc="#006ad9", logo="#007aff", paper="#f5f5f7", line="#e3e3e8", dash="#d2d2d7", soft="#eef6ff", ink="#1d1d1f", ink2="#515154", ink3="#6e6e73",
                 font="-apple-system,BlinkMacSystemFont,system-ui,'Segoe UI',Roboto,Arial,sans-serif", head="-apple-system,BlinkMacSystemFont,system-ui,'Segoe UI',Roboto,Arial,sans-serif", rb=8),
    "aurora": dict(acc="#6750a4", logo="#6750a4", paper="#fef7ff", card="#f3edf7", line="#f3edf7", dash="#cac4d0", soft="#eaddff", ink="#1d1b20", ink2="#49454f", ink3="#625d69",
                   font="Roboto,system-ui,'Segoe UI',Arial,sans-serif", head="Roboto,system-ui,'Segoe UI',Arial,sans-serif", r=24, rb=24),
    "panel": dict(acc="#0067c0", logo="#0067c0", paper="#f3f3f3", card="#fcfcfc", line="#e0e0e0", dash="#c8c8c8", soft="#dbeaf8", ink="#1a1a1a", ink2="#5d5d5d", ink3="#6b6b6b",
                  font="'Segoe UI Variable Text','Segoe UI',system-ui,Arial,sans-serif", head="'Segoe UI Variable Text','Segoe UI',system-ui,Arial,sans-serif", r=8, rb=4),
    "terminal": dict(acc="#0f6b2f", logo="#0f6b2f", paper="#f4f4ef", card="#fbfbf7", line="#8da38d", dash="#8da38d", soft="#dcefdc", ink="#1c2b1c", ink2="#476047", ink3="#5f745f",
                     font=_MONO, head=_MONO, r=0, rb=0),
    "zeitung": dict(acc="#a31d14", logo="#a31d14", paper="#f6f2e7", card="#fbf9f2", line="#d6cfbb", dash="#bdb6a2", soft="#f3dcd8", ink="#161616", ink2="#4a4640", ink3="#6b655a",
                    font=_SERIF, head=_SERIF, r=0, rb=0),
    "pop": dict(acc="#c81e63", logo="#ff4f81", paper="#fff4d6", line="#111111", dash="#cfc6a5", soft="#fff0f5", ink="#111111", ink2="#3a3a3a", ink3="#555555",
                head="'Arial Black','Segoe UI Black',Arial,sans-serif", bw=2),
}.items()}
assert set(MAIL_LOOK) == set(DESIGNS)


@functools.lru_cache(maxsize=16)
def logo_png(color):
    """Das Logo (orange mit weißem Druckkopf) in einer anderen Farbe: Das Blau der Logofarbe (15) ist der Weißanteil."""
    im = Image.open(mail.LOGO).convert("RGBA")
    white = im.getchannel("B").point(lambda b: max(0, min(255, (b - 15) * 255 // 240)))
    out = Image.composite(Image.new("RGBA", im.size, "#ffffff"), Image.new("RGBA", im.size, color), white)
    out.putalpha(im.getchannel("A"))
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue()


def hello_text():
    """Begrüßung der Werkstatt auf der Anmeldeseite; leer = nichts anzeigen."""
    with db() as con:
        return text_setting(con, "hello_text")


def build_mail(to, subject, text, html_with_cid):
    """Mail im Aussehen der Werkstatt: Logo in der Akzentfarbe, Werkstattname als Absendername."""
    design, shop = look()
    color = MAIL_LOOK[design]["logo"]
    return mail.build(to, subject, text, html_with_cid, sender=shop,
                      logo=None if color == MAIL_LOOK["werkstatt"]["logo"] else logo_png(color))


@app.context_processor
def helpers():
    design, shop_name = look()
    return {"design": design, "shop_name": shop_name, "designs": DESIGNS,
            "mail_look": {**MAIL_LOOK[design], "shop": shop_name or "PleasePrintit"}, **{"domain": domain, "kind": kind, "statuses": STATUSES, "fmt_dims": fmt_dims, "reasons": REASONS,
            "reason_text": reason_text, "reason_short": reason_short, "_": _, "status_label": status_label,
            "color_name": color_name, "num": num, "dec": dec, "money": money, "PRINTED": PRINTED, "cur": cur, "cur_code": cur_code, "currencies": CURRENCIES, "languages": i18n.LANGS,
            "js_texts": lambda: i18n.js_texts(g.lang), "saved_slot": saved_slot, "window_label": window_label,
            "has_way": has_way, "friends_ntfy": friends_server,
            "demo": DEMO, "hello_text": hello_text, "year": time.localtime().tm_year, "public": public, "max_qty": MAX_QTY,
            "sso": OIDC_NAME if OIDC_ISSUER else "", "link_key": link_key,
            "local_login": LOCAL_LOGIN, "oidc_auto_create_users": bool(OIDC_ISSUER and OIDC_AUTO_CREATE_USERS)}}


# ponytail: Fehlversuche im Arbeitsspeicher (ein Prozess); nach Neustart leer. Reicht für einen Freundeskreis.
FAILS = {}
MAX_FAILS, FAIL_WINDOW = 10, 15 * 60


def too_many_fails(ip, purpose):
    ip = (ip, purpose)
    now = time.monotonic()
    FAILS[ip] = [t for t in FAILS.get(ip, []) if now - t < FAIL_WINDOW]
    return len(FAILS[ip]) >= MAX_FAILS


def fail(ip, purpose):
    ip = (ip, purpose)
    FAILS.setdefault(ip, []).append(time.monotonic())


def slowed():
    return render_template("login.html", error=_("Zu viele Fehlversuche. Bitte 15 Minuten warten.")), 429


def sign_in(uid):
    session.clear()
    session.permanent = True
    session["csrf"] = secrets.token_urlsafe(24)
    session["uid"] = uid
    with db() as con:
        session["epoch"] = text_setting(con, "session_epoch")
        if uid:
            session["user_version"] = con.execute("SELECT session_version FROM users WHERE id = ?", (uid,)).fetchone()[0]


def safe_next(nxt=None):
    """Nur Pfade auf dieser Seite, damit niemand über den Login auf fremde Seiten weiterleiten kann."""
    if nxt is None:
        nxt = request.form.get("next", "")
    # isprintable: Browser werfen Tab und Zeilenumbruch aus URLs, aus "/<Tab>/fremd.example" würde "//fremd.example"
    ok = nxt.isprintable() and nxt.startswith("/") and not nxt.startswith(("//", "/\\")) and not urlparse(nxt).netloc
    return nxt if ok else url_for("index")


@app.post("/login")
def login():
    ip = request.remote_addr
    if too_many_fails(ip, "login"):
        return slowed()
    name = request.form.get("name", "").strip()
    pw = request.form.get("password", "")
    if name.lower() == "admin":
        if same(pw, ADMIN_PASSWORD):
            sign_in(None)
            session["admin"] = True
            return redirect(safe_next())
    else:
        with db() as con:
            u = con.execute("SELECT * FROM users WHERE name = ? AND active = 1", (name,)).fetchone()
        if u and check_password_hash(u["pw"], pw):
            sign_in(u["id"])
            return redirect(safe_next())
    fail(ip, "login")
    return render_template("login.html", error=_("Name oder Passwort falsch.")), 401


# --- Farm: Anmeldung per OpenID Connect (Authentik u. a.) ----------------------
# E-Mail-Adressen werden bewusst nicht zum Zuordnen benutzt.

def env_flag(name, default):
    value = os.environ.get(name, "").strip().lower()
    if not value:
        return default
    if value in ("1", "true", "yes", "on"):
        return True
    if value in ("0", "false", "no", "off"):
        return False
    raise ValueError(f"{name}: true/false erwartet")


def oidc_group_mapping():
    raw = os.environ.get("OIDC_GROUP_MAPPING", "").strip()
    if not raw:
        return None
    try:
        mapping = json.loads(raw)
    except ValueError as e:
        raise ValueError("OIDC_GROUP_MAPPING: ungültiges JSON") from e
    if not isinstance(mapping, dict) or any(
        role not in {"admin", "user"} or not isinstance(groups, list)
        or any(not isinstance(group, str) or not group.strip() for group in groups)
        for role, groups in mapping.items()
    ):
        raise ValueError("OIDC_GROUP_MAPPING: JSON-Objekt mit Gruppenlisten für admin und user erwartet")
    return mapping


OIDC_AUTH_MAX_AGE = 24 * 3600   # danach neue Anmeldung, damit Gruppenrechte nachziehen
OIDC_ISSUER = os.environ.get("OIDC_ISSUER", "").strip()
OIDC_NAME = os.environ.get("OIDC_NAME", "").strip() or "SSO"
LOCAL_LOGIN = env_flag("LOCAL_LOGIN", True)
OIDC_AUTO_CREATE_USERS = env_flag("OIDC_AUTO_CREATE_USERS", False)
OIDC_AUTOLOGIN = env_flag("OIDC_AUTOLOGIN", False)
OIDC_GROUP_MAPPING = oidc_group_mapping()
OIDC_SCOPES = os.environ.get("OIDC_SCOPES", "").split() or ["openid", "profile"]
if not LOCAL_LOGIN and not OIDC_ISSUER:
    raise ValueError("LOCAL_LOGIN=false benötigt OIDC_ISSUER")
if not LOCAL_LOGIN and not (OIDC_GROUP_MAPPING or {}).get("admin"):   # sonst kommt niemand mehr in die Werkstatt
    raise ValueError("LOCAL_LOGIN=false benötigt OIDC_GROUP_MAPPING mit einer admin-Gruppe")
if "openid" not in OIDC_SCOPES:
    raise ValueError("OIDC_SCOPES benötigt openid")

oauth = OAuth(app)
if OIDC_ISSUER:
    oauth.register("sso", client_id=os.environ.get("OIDC_CLIENT_ID"), client_secret=os.environ.get("OIDC_CLIENT_SECRET"),
                   server_metadata_url=OIDC_ISSUER.rstrip("/") + "/.well-known/openid-configuration",
                   client_kwargs={"scope": " ".join(OIDC_SCOPES), "code_challenge_method": "S256", "default_timeout": 10})


def sso_error(text, code=403):
    return render_template("login.html", error=text), code


@app.get("/sso/login")
def oidc_login():
    if not OIDC_ISSUER:
        abort(404)
    session.pop("sso_invite", None)
    session.pop("sso_link", None)
    session["sso_next"] = safe_next(request.args.get("next", ""))
    if g.user and request.args.get("link"):
        # Marke aus dem Profil: Eine fremde Seite kann so keine Verknüpfung anstoßen
        key = session.get("link_key")
        if not key or not hmac.compare_digest(request.args["link"].encode(), key.encode()):
            abort(403)
        session["sso_link"] = g.user["id"]
    elif invite_ := request.args.get("invite", "")[:100]:
        session["sso_invite"] = invite_
    try:
        return oauth.sso.authorize_redirect(public("oidc_callback"))
    except Exception as e:   # Anbieter nicht erreichbar oder falsch eingerichtet
        app.logger.warning("SSO-Start fehlgeschlagen: %s", e)
        return sso_error(_("Die Anmeldung per {name} klappt gerade nicht.", name=OIDC_NAME), 502)


@app.get("/sso/callback")
def oidc_callback():
    if not OIDC_ISSUER:
        abort(404)
    ip = request.remote_addr
    try:   # prüft state, nonce, Signatur, Aussteller und Ablauf
        info = oauth.sso.authorize_access_token()["userinfo"]
        ident = f"{info['iss']}|{info['sub']}"
    except Exception as e:
        app.logger.warning("SSO-Antwort abgelehnt: %s", e)
        return sso_error(_("Die Anmeldung per {name} klappt gerade nicht.", name=OIDC_NAME))
    link, invite_ = session.pop("sso_link", None), session.pop("sso_invite", None)
    nxt = session.pop("sso_next", url_for("index"))
    role = "user"
    if OIDC_GROUP_MAPPING is not None:
        groups = info.get("groups")
        groups = groups if isinstance(groups, list) else []
        role = next((candidate for candidate in ("admin", "user")
                     if any(group in groups for group in OIDC_GROUP_MAPPING.get(candidate, []))), None)
        if role is None:
            if session.get("oidc") == ident:
                session.clear()
                g.admin, g.user = False, None
            return sso_error(_("Deine Gruppen erlauben keine Anmeldung mit {name}.", name=OIDC_NAME))
    with WRITE, db() as con:   # GET, deshalb hier selbst sperren
        u = con.execute("SELECT * FROM users WHERE oidc = ?", (ident,)).fetchone()
        if link:
            if not g.user or g.user["id"] != link:
                return sso_error(_("Die Anmeldung per {name} klappt gerade nicht.", name=OIDC_NAME))
            if (u and u["id"] != link) or g.user["oidc"] not in (None, ident):   # nie stillschweigend ersetzen
                return sso_error(_("Dieses {name}-Konto ist schon mit einem anderen Konto verknüpft.", name=OIDC_NAME))
            con.execute("UPDATE users SET oidc = ? WHERE id = ?", (ident, link))
            return redirect(url_for("profile"))
        if u:
            if not u["active"]:
                return sso_error(_("Dieses Konto ist gesperrt."))
            uid = u["id"]
        else:
            if not OIDC_AUTO_CREATE_USERS and too_many_fails(ip, "invite"):
                return slowed()
            token = (invite_ or "").strip()
            token = token.lower() if len(token) in (5, INVITE_LEN) else token
            inv = token and con.execute("SELECT 1 FROM invites WHERE token = ? AND used_by IS NULL "
                                        "AND julianday('now') - julianday(created) < ?", (token, INVITE_DAYS)).fetchone()
            if not inv and not OIDC_AUTO_CREATE_USERS:
                fail(ip, "invite")
                if not LOCAL_LOGIN:
                    return sso_error(_("Zu diesem {name}-Konto gibt es hier noch kein Konto. Du brauchst eine Einladung.", name=OIDC_NAME))
                return sso_error(_("Zu diesem {name}-Konto gibt es hier noch kein Konto. Du brauchst eine Einladung, oder du meldest dich mit Passwort an und verknüpfst es im Profil.", name=OIDC_NAME))
            uid = create_sso_user(con, info, ident)
            if inv:
                con.execute("UPDATE invites SET used_by = ? WHERE token = ?", (uid, token))
    sign_in(uid)
    session["oidc"] = ident
    session["oidc_auth_time"] = int(time.time())
    if role == "admin":
        session["admin"] = True
    return redirect(nxt)


@app.post("/me/sso/unlink")
def oidc_unlink():
    if not g.user:
        abort(403)
    with db() as con:
        con.execute("UPDATE users SET oidc = NULL WHERE id = ?", (g.user["id"],))
    return redirect(url_for("profile"))


def link_key():
    if "link_key" not in session:
        session["link_key"] = secrets.token_urlsafe(16)
    return session["link_key"]


def create_sso_user(con, info, ident):
    """Neues Konto mit freiem Namen aus dem SSO-Profil; das Zufallspasswort kennt niemand."""
    base = re.sub(r"[^A-Za-z0-9_.-]", "", str(info.get("preferred_username") or ""))[:26]
    if len(base) < 3 or base.lower() == "admin":
        base = "freund"
    name, n = base, 1
    while con.execute("SELECT 1 FROM users WHERE name = ?", (name,)).fetchone():
        n += 1
        name = f"{base}{n}"
    return con.execute("INSERT INTO users (name, pw, created, lang, oidc) VALUES (?, ?, ?, ?, ?)",
                       (name, generate_password_hash(secrets.token_urlsafe(32)), now(con), g.lang, ident)).lastrowid


@app.post("/logout")
def logout():
    session.clear()
    r = redirect(url_for("index", autologin=0) if OIDC_AUTOLOGIN and OIDC_ISSUER else url_for("index"))
    # Nur "cache": "cookies" löscht auch die Cookies aller Nachbar-Subdomains (z. B. SSO), "storage" die Hell/Dunkel-Wahl
    r.headers["Clear-Site-Data"] = '"cache"'
    return r


@app.route("/invite/<token>", methods=["GET", "POST"])
def invite(token):
    ip = request.remote_addr
    if too_many_fails(ip, "invite"):
        return slowed()
    token = token.strip().lower() if len(token.strip()) in (5, INVITE_LEN) else token   # kurze Codes: Groß/Klein egal
    with db() as con:
        inv = con.execute("SELECT * FROM invites WHERE token = ? AND used_by IS NULL "
                          "AND julianday('now') - julianday(created) < ?", (token, INVITE_DAYS)).fetchone()
        if not inv:
            fail(ip, "invite")
            return render_template("login.html", error=_("Diese Einladung ist ungültig oder abgelaufen.")), 404
        if request.method == "GET":
            return render_template("invite.html")
        name = request.form.get("name", "").strip()
        pw = request.form.get("password", "")
        if not NAME_RE.match(name) or name.lower() == "admin":
            return render_template("invite.html", error=_("Name: 3–30 Zeichen, nur Buchstaben, Ziffern, . _ -")), 400
        if len(pw) < 8:
            return render_template("invite.html", error=_("Passwort: mindestens 8 Zeichen.")), 400
        try:
            cur = con.execute("INSERT INTO users (name, pw, created, lang) VALUES (?, ?, ?, ?)",
                              (name, generate_password_hash(pw), now(con), g.lang))
        except sqlite3.IntegrityError:
            return render_template("invite.html", error=_("Dieser Name ist schon vergeben.")), 400
        con.execute("UPDATE invites SET used_by = ? WHERE token = ?", (cur.lastrowid, token))
    sign_in(cur.lastrowid)
    return redirect(url_for("index"))


# --- Aufträge ----------------------------------------------------------------

@app.get("/")
def index():
    if not (g.admin or g.user):
        if OIDC_AUTOLOGIN and OIDC_ISSUER and request.args.get("autologin") != "0":
            return redirect(url_for("oidc_login", next=request.args.get("next")))
        return render_template("login.html")
    where, args = [], []
    f = request.args
    arch = g.admin and f.get("archiv") == "1"
    if f.get("status") in STATUSES:
        where.append("l.status = ?")
        args.append(f["status"])
    if g.admin:
        if (user_id := parse_id(f.get("user", ""))) is not None:
            where.append("l.user_id IS ?")
            args.append(user_id or None)  # 0 = eigene Aufträge des Administrators
        if f.get("kind") == "link":
            where.append("l.file IS NULL")
        elif f.get("kind") == "file":
            where.append("l.file IS NOT NULL")
        if q := f.get("q", "").strip():
            where.append("(l.title LIKE ? OR l.url LIKE ? OR l.file_name LIKE ? OR u.name LIKE ?)")
            args += [f"%{q}%"] * 4
        for key, op in (("von", ">="), ("bis", "<=")):   # Zeitraum (Eingereicht), aus <input type="date">
            if DATE_RE.match(f.get(key, "")):
                where.append(f"{iso('l.created')} {op} ?")
                args.append(f[key])
        where.append("COALESCE(l.archived, '') != ''" if arch else "COALESCE(l.archived, '') = ''")
    else:
        where.append("l.user_id = ?")
        args.append(g.user["id"])
    sql = ("SELECT l.*, u.name AS user_name FROM links l LEFT JOIN users u ON u.id = l.user_id"
           + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY l.id DESC")
    with db() as con:
        if g.admin:
            auto_archive(con)
        entries = con.execute(sql, args).fetchall()
        people = con.execute("SELECT id, name FROM users ORDER BY name").fetchall() if g.admin else []
        mode, rates = order_estimate_settings(con)
        costs = {}
        for e in entries:
            cost = estimate(con, e)
            if cost:
                costs[e["id"]] = (cost[0], order_cost_estimate(con, e, cost, mode, rates)[0])
        pays = {e["id"]: pay_info(con, e) for e in entries}
        scope = (f"COALESCE(archived, '') {'!=' if arch else '='} ''", ()) if g.admin else ("user_id = ?", (g.user["id"],))
        counts = dict(con.execute(f"SELECT status, COUNT(*) FROM links WHERE {scope[0]} GROUP BY status",
                                  scope[1]).fetchall())
        printer_url = text_setting(con, "printer_url") if g.admin and not arch else ""
        printer_key = secret_state(con, "MOONRAKER_API_KEY")[0] if printer_url else ""
    machine = moonraker.cached_status(printer_url, printer_key) if printer_url else {"configured": False}
    schedule_makerworld_fill()
    return render_template("list.html", entries=entries, people=people, f=f, costs=costs, counts=counts, arch=arch,
                           pays=pays, machine=machine)


@app.post("/archive")
def archive():
    """Aufträge ins Archiv legen oder zurückholen: einzeln vom Auftrag aus oder mehrere aus der Liste."""
    ids = [n for i in request.form.getlist("id") if (n := parse_id(i)) is not None]
    with db() as con:
        stamp = "" if request.form.get("action") == "restore" else now(con)
        con.executemany("UPDATE links SET archived = ? WHERE id = ?", [(stamp, i) for i in ids])
    return redirect(safe_next())


def new_page(error=None, code=200):
    with db() as con:
        prepay = pay_mode(con) if g.user and g.user["prepay"] else ""
        return render_template("new.html", error=error, options=filament_options(con), bed=bed(con), prepay=prepay,
                               balance=balance(con, g.user["id"]) if prepay == "credit" else None), code


@app.get("/new")
def new():
    return new_page()


@app.post("/orders")
def create_order():
    """Ein Auftrag mit entweder Link oder 3D-Dateien, dazu Filament/Farbe."""
    files = [f for f in request.files.getlist("model") if f.filename]
    has_file = bool(files)
    if len(files) > MAX_PARTS:
        return new_page(_("Höchstens {n} Dateien pro Auftrag.", n=MAX_PARTS), 400)
    url = request.form.get("url", "").strip()[:2000]
    title = request.form.get("title", "").strip()[:200]
    if has_file == bool(url):
        return new_page(_("Bitte entweder einen Link oder eine 3D-Datei angeben."), 400)
    if DEMO and url:
        return new_page(_("In der Demo bitte eine 3D-Datei hochladen, Links sind gesperrt."), 400)
    # nur http/https, damit kein "javascript:"-Link gespeichert werden kann
    if url and not valid_http_url(url):
        return new_page(_("Bitte einen Link mit http:// oder https:// eingeben."), 400)
    with db() as con:
        choice = parse_choice(con, request.form.get("choice"))
        if not choice and con.execute("SELECT 1 FROM filaments").fetchone():
            return new_page(_("Bitte Filament und Farbe auswählen."), 400)
        filament, color, color_hex = choice or (None, None, None)
        # ponytail: Maße misst der Browser des Freundes (umgehbar); Server-Messung für 3MF wäre deutlich aufwendiger
        # eine Maßangabe je Datei, in derselben Reihenfolge
        axes = [request.form.getlist(k) for k in ("dims_x", "dims_y", "dims_z")]
        sizes = [parse_dims({"dims_x": x, "dims_y": y, "dims_z": z}) for x, y, z in zip(*axes)]
        for dims in sizes:
            if dims and not g.admin and not fits(dims, bed(con)):
                return new_page(_("Das Modell ({dims} mm) passt nicht in den Druckbereich ({bed} mm).",
                                  dims=dec(fmt_dims(dims)), bed=dec(fmt_dims(bed(con)))), 400)
        if err := limit_error(con):
            return new_page(err, 400)
    extra = {"filament": filament, "color": color, "color_hex": color_hex,
             "qty": parse_qty(request.form),
             "requestor_note": request.form.get("requestor_note", "").strip()[:2000] or None}
    if has_file:
        return save_file_order(files, [fmt_dims(d) if d else None for d in sizes], title, extra)
    extra["dims"] = fmt_dims(sizes[0]) if sizes and sizes[0] else None
    return save_link_order(url, title, extra, request.files.get("image"))


def order_color_error(con, extra):
    if extra["filament"] and parse_choice(con, request.form.get("choice")) != (
            extra["filament"], extra["color"], extra["color_hex"]):
        return _("Die gewählte Filamentfarbe ist nicht mehr verfügbar.")
    return None


def save_link_order(url, title, extra, upload=None):
    with db() as con:
        creds = preview_creds(con)
    p = preview(url, creds)
    if p["error"]:
        app.logger.warning("Vorschau für %s: %s", url, p["error"])
    # eigenes Bild des Einsenders hat Vorrang (Seiten wie MakerWorld sperren den Abruf)
    data = upload.read(MAX_IMAGE + 1) if upload else b""
    if data and image_ext(data) and len(data) <= MAX_IMAGE:
        p["image"] = (data, image_ext(data))
    with WRITE, db() as con:
        if err := order_color_error(con, extra) or limit_error(con):
            return new_page(err, 400)
        link_id = insert(con, title=title or p["title"] or domain(url), url=url, site=p["site"], **extra)
        if p["image"]:
            save_image(con, link_id, *p["image"])
    return redirect(url_for("entry", link_id=link_id))


def store_model(f):
    """Upload prüfen und unter Zufallsnamen ablegen (Originalname wird nie als Pfad benutzt).
    → dict mit den Spalten für links, oder None bei ungültiger Datei."""
    tmp = os.path.join(MODELS, secrets.token_hex(16) + ".upload")
    f.save(tmp)
    k = model_kind(tmp)
    if not k:
        os.remove(tmp)
        return None
    name = tmp.removesuffix(".upload") + "." + k
    os.replace(tmp, name)
    return {"file": os.path.basename(name), "file_name": " ".join(os.path.basename(f.filename.replace("\\", "/")).split())[:200],
            "size": os.path.getsize(name), "volume": volume_cm3(name, k)}


def store_models(files):
    """Alle oder keine: → Liste wie store_model, oder None, wenn eine Datei ungültig ist."""
    done = []
    for f in files:
        m = store_model(f)
        if not m:
            drop_files(done)
            return None
        done.append(m)
    return done


def drop_files(models):
    for m in models:
        drop_confined(MODELS, m["file"])


def add_thumbnail(con, link_id, m):
    if m["file"].endswith(".3mf") and (thumb := embedded_thumbnail(os.path.join(MODELS, m["file"]), MAX_IMAGE)):
        save_image(con, link_id, thumb, "png")


def save_file_order(files, sizes, title, extra):
    models = store_models(files)
    with WRITE, db() as con:
        err = ((order_color_error(con, extra) or limit_error(con, sum(m["size"] for m in models))) if models
               else _("Nur echte STL-, 3MF- oder STEP-Dateien bis 100 MB."))
        if err:
            drop_files(models or [])
            return new_page(err, 400)
        for i, m in enumerate(models):
            m["dims"] = sizes[i] if i < len(sizes) else None
        # Spalten schon vor dem Abbuchen in insert() vollständig setzen
        vols = [m["volume"] for m in models]
        link_id = insert(con, title=title or os.path.splitext(models[0]["file_name"])[0], url="",
                         file=models[0]["file"], file_name=models[0]["file_name"], size=sum(m["size"] for m in models),
                         volume=sum(vols) if all(vols) else None, dims=models[0]["dims"] if len(models) == 1 else None,
                         **extra)
        for m in models:
            add_part(con, link_id, m)
        sync_parts(con, link_id)
        settle(con, link_id)
        add_thumbnail(con, link_id, models[0])
    return redirect(url_for("entry", link_id=link_id))


@app.errorhandler(413)
def too_large(_err):
    return new_page(_("Die Datei ist zu groß (max. 100 MB)."), 413)


@app.errorhandler(HTTPException)
def friendly_error(err):
    """Fehler immer als normale Seite mit verständlichem Text, nie als rohes „Bad Request“."""
    if request.path.startswith("/api/v1/"):   # die Schnittstelle antwortet immer mit JSON
        return jsonify(error=err.name), err.code
    if err.code == 413:
        return too_large(err)
    if not hasattr(g, "lang"):   # Routing-Fehler (z. B. 404) laufen vor load_user
        g.nonce, g.admin, g.user, g.lang = secrets.token_urlsafe(16), False, None, pick_lang()
    if err.code == 403 and not (g.admin or g.user):
        return render_template("error.html", code=403, text=_(
            "Du bist nicht angemeldet, oder die Sitzung ist abgelaufen. Bitte melde dich neu an.")), 403
    general = {400: _("Das hat nicht geklappt. Bitte prüfe deine Eingabe und versuche es noch einmal."),
               403: _("Dafür hast du keine Berechtigung."),
               404: _("Diese Seite oder dieser Auftrag existiert nicht (mehr)."),
               405: _("Diese Aktion ist hier nicht möglich."),
               409: _("Das wurde schon erledigt.")}
    if err.code >= 500:
        reference = secrets.token_hex(8)
        original = getattr(err, "original_exception", None)
        app.logger.error("Fehlerreferenz %s", reference,
                         exc_info=(type(original), original, original.__traceback__) if original else None)
        text = _("Ein Serverfehler ist aufgetreten. Protokollreferenz: {reference}", reference=reference)
        return render_template("error.html", text=text, code=err.code), err.code
    # eigene Texte (abort(400, "…")) sind schon übersetzt; die Standardtexte von Werkzeug ersetzen wir
    text = err.description if err.code in (400, 403, 409) and err.description not in (type(err).description, None) \
        else general.get(err.code, _("Es ist ein Fehler aufgetreten. Bitte versuche es noch einmal."))
    return render_template("error.html", text=text, code=err.code), err.code


FILL_MAKERWORLD = threading.Lock()
MAKERWORLD_TRIED = set()   # ponytail: nur im Speicher; nach einem Neustart wird ein Fehlschlag einmal neu versucht


def makerworld_missing(con):
    """Aufträge mit MakerWorld-Link ohne Bild, die in diesem Prozess noch nicht versucht wurden."""
    if not text_setting(con, "makerworld_api"):
        return []
    return [(r["id"], r["url"]) for r in con.execute(
        "SELECT id, url FROM links WHERE COALESCE(image, '') = '' AND url LIKE '%makerworld.com%/models/%'")
        if r["id"] not in MAKERWORLD_TRIED]


def fill_makerworld_images(rows):
    """Fehlende MakerWorld-Bilder nachholen (PR #28). Der Titel, den der Freund eingegeben hat, bleibt. Wirft nicht."""
    for link_id, url in rows:
        MAKERWORLD_TRIED.add(link_id)   # jeder Auftrag nur einmal, auch wenn der Abruf scheitert
        try:
            p = preview(url, {"makerworld": True})
            if p["error"]:
                app.logger.warning("Vorschau für %s: %s", url, p["error"])
            if not p["image"]:
                continue
            with app.app_context(), WRITE, db() as con:
                g.admin = True   # save_image liest den Auftrag über get_entry
                cur = con.execute("SELECT image, site FROM links WHERE id = ?", (link_id,)).fetchone()
                if not cur or cur["image"]:
                    continue   # gelöscht oder zwischenzeitlich selbst hochgeladen
                save_image(con, link_id, *p["image"])
                if p["site"] and not cur["site"]:
                    con.execute("UPDATE links SET site = ? WHERE id = ?", (p["site"], link_id))
        except Exception:
            app.logger.exception("MakerWorld-Vorschau für Auftrag %s", link_id)


def schedule_makerworld_fill():
    """Startet das Nachholen im Hintergrund, ohne die Seite warten zu lassen. Nur ein Lauf gleichzeitig."""
    with db() as con:
        rows = makerworld_missing(con)
    if not rows or not FILL_MAKERWORLD.acquire(blocking=False):
        return

    def run():
        try:
            fill_makerworld_images(rows)
        finally:
            FILL_MAKERWORLD.release()

    threading.Thread(target=run, daemon=True).start()


@app.get("/entry/<int:link_id>")
def entry(link_id):
    schedule_makerworld_fill()
    watch_url, watch_key, wanted = "", "", ""
    with db() as con:
        e = get_entry(con, link_id)
        parts = parts_of(con, link_id)
        # ältere Aufträge: Volumen einmalig nachrechnen (0 = nicht lesbar); STEP misst der Browser
        if todo := [p for p in parts if p["volume"] is None and kind(p) != "step"]:
            for p in todo:
                con.execute("UPDATE parts SET volume = ? WHERE id = ?",
                            (volume_cm3(os.path.join(MODELS, p["file"]), kind(p)) or 0, p["id"]))
            sync_parts(con, link_id)
            e, parts = get_entry(con, link_id), parts_of(con, link_id)
        part = pick_part(parts)
        owner = con.execute("SELECT name FROM users WHERE id = ?", (e["user_id"],)).fetchone()
        printer_url = text_setting(con, "printer_url") if g.admin and e["status"] == "geplant" else ""
        printer_key = secret_state(con, "MOONRAKER_API_KEY")[0] if printer_url else ""
        wanted = e["print_file"] or ""
        watch_url = text_setting(con, "printer_url") if text_setting(con, "camera_url") and wanted else ""
        watch_key = secret_state(con, "MOONRAKER_API_KEY")[0] if watch_url else ""
        note_log = con.execute("SELECT n.*, u.name FROM note_log n LEFT JOIN users u "
                               "ON u.id = n.user_id WHERE n.link_id = ? ORDER BY n.id DESC", (link_id,)).fetchall()
        comments = con.execute("SELECT c.*, u.name FROM comments c LEFT JOIN users u "
                               "ON u.id = c.user_id WHERE c.link_id = ? ORDER BY c.id", (link_id,)).fetchall()
        cost = estimate(con, e)
        estimate_mode, rates = order_estimate_settings(con)
        shown_cost, print_minutes, waiting_for_time = order_cost_estimate(con, e, cost, estimate_mode, rates)
        page = dict(e=e, place=queue_place(con, e), used=usage_of(con, link_id),
                    wasted=usage_of(con, link_id, 1) if g.admin else [],
                    can_repeat=owns(e) and e["status"] in PRINTED and repeat_color_available(con, e),
                    owner=owner["name"] if owner else _("ich"), bed=bed(con),
                    cost=cost, shown_cost=shown_cost, estimate_mode=estimate_mode,
                    advanced=rates is not None, waiting_for_time=waiting_for_time,
                    print_time=print_time_text(print_minutes), print_time_override=print_time_text(e["print_minutes"]),
                    flow=flow(con, e), windows=windows_of(con, link_id), options=filament_options(con), pay=pay_info(con, e),
                    can_resubmit=can_resubmit(e), can_edit=can_edit(e), tip=text_setting(con, "tip_url"),
                    gcodes=gcodes_of(con, link_id) if g.admin else [],
                    friends=con.execute("SELECT id, name FROM users WHERE active = 1 ORDER BY name").fetchall()
                    if g.admin and e["user_id"] is None else [],
                    slicers=slicer_links(con, e, parts) if g.admin else [],
                    parts=parts, part=part, comments=comments, note_log=note_log)
    page["machine"] = moonraker.cached_status(printer_url, printer_key) if printer_url else {"configured": False}
    page["cfs"] = creality.cached_slots(urlparse(printer_url).hostname or "") if printer_url else None
    seen = moonraker.cached_status(watch_url, watch_key) if watch_url else {}
    page["live"] = bool(seen.get("ok") and seen.get("state") in ("printing", "paused")
                        and camera.leaf(seen.get("filename")) == wanted)
    page["photo_size"] = photo_size(e["photo"]) if e["photo"] else None
    return render_template("detail.html", **page)


NO_FILAMENT = "Filament nicht vorrätig"


def owns(e):
    """Gehört der Auftrag dem, der gerade angemeldet ist? (Werkstatt: ihre eigenen Aufträge)"""
    return bool((e["user_id"] is None) if g.admin else (g.user and e["user_id"] == g.user["id"]))


def can_resubmit(e):
    """Nur der Besitzer, nur bei 'Filament nicht vorrätig', nur einmal."""
    return owns(e) and e["status"] == "abgelehnt" and e["reason"] == NO_FILAMENT and not e["successor"]


@app.post("/entry/<int:link_id>/print-time")
def save_print_time(link_id):
    value = request.form.get("print_time", "").strip()
    minutes = None
    if value:
        match = re.fullmatch(r"([0-9]{1,4}):([0-5][0-9])", value)
        if match is None:
            abort(400, _("Bitte die Druckzeit als Stunden und Minuten eingeben, z. B. 2:30."))
        hours, mins = map(int, match.groups())
        minutes = hours * 60 + mins
        if not minutes:
            abort(400, _("Bitte die Druckzeit als Stunden und Minuten eingeben, z. B. 2:30."))
    with db() as con:
        get_entry(con, link_id)
        con.execute("UPDATE links SET print_minutes = ? WHERE id = ?", (minutes, link_id))
    return redirect(url_for("entry", link_id=link_id))


def can_edit(e):
    """Besitzer darf seinen Auftrag ändern oder löschen, solange er „neu“ ist (die Werkstatt nutzt ihre eigenen Wege)."""
    return bool(g.user) and owns(e) and e["status"] == "neu" and not e["archived"]


@app.post("/entry/<int:link_id>/assign")
def assign_order(link_id):
    """Werkstatt teilt einen selbst angelegten Auftrag einem Freund zu (Issue #26, Plan von elpatron68).
    Nur einmal und nur von „ich“ weg. Kontingent und Speicherplatz zählen hier nicht; der Freund bekommt eine Mail."""
    name = request.form.get("friend", "").strip()
    with WRITE, db() as con:
        e = get_entry(con, link_id)
        if e["user_id"] is not None:
            abort(409, _("Der Auftrag hat schon einen Auftraggeber."))
        u = con.execute("SELECT id FROM users WHERE name = ? AND active = 1", (name,)).fetchone() if name else None
        if not u:   # Namen sind eindeutig (ohne Groß/klein), die Vervollständigung schlägt nur aktive Freunde vor
            abort(400, _("Bitte einen Freund auswählen."))
        if not con.execute("UPDATE links SET user_id = ? WHERE id = ? AND user_id IS NULL", (u["id"], link_id)).rowcount:
            abort(409, _("Der Auftrag hat schon einen Auftraggeber."))
        settle(con, link_id, ("geplant", *PRINTED))   # fertig und unbezahlt: nur jetzt, ein späteres Aufladen bucht nicht nach
        e = get_entry(con, link_id)
        tell_friend(con, e, lambda: _("Die Werkstatt hat dir diesen Auftrag zugeordnet."))
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/edit")
def edit_order(link_id):
    """Freund ändert Titel, Stückzahl und Filament/Farbe seines neuen Auftrags; die Werkstatt bekommt eine Meldung."""
    title = request.form.get("title", "").strip()[:200]
    if not title:
        abort(400, _("Bitte einen Titel eingeben."))
    with WRITE, db() as con:
        e = get_entry(con, link_id)
        if not can_edit(e):
            abort(400, _("Der Auftrag ist schon eingeplant und lässt sich nicht mehr ändern."))
        if e["price"] is not None or e["deal"]:   # Preis steht schon: Stückzahl/Filament nicht mehr still ändern
            abort(400, _("Die Werkstatt hat schon einen Preis genannt. Bitte schreib ihr einen Kommentar."))
        choice = parse_choice(con, request.form.get("choice")) if request.form.get("choice") else None
        if request.form.get("choice") and not choice:
            abort(400, _("Die gewählte Filamentfarbe ist nicht mehr verfügbar."))
        filament, color, color_hex = choice or (e["filament"], e["color"], e["color_hex"])
        con.execute("UPDATE links SET title = ?, qty = ?, filament = ?, color = ?, color_hex = ? WHERE id = ?",
                    (title, parse_qty(request.form), filament, color, color_hex, link_id))
        name = g.user["name"]
        notify_workshop(con, get_entry(con, link_id), lambda: _("{name} hat einen Auftrag geändert", name=name))
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/cancel")
def cancel_order(link_id):
    """Freund löscht seinen neuen Auftrag samt Dateien. Schon bezahlte Aufträge bleiben (Rückerstattung über die Werkstatt)."""
    with WRITE, db() as con:
        e = get_entry(con, link_id)
        if not can_edit(e):
            abort(400, _("Der Auftrag ist schon eingeplant und lässt sich nicht mehr löschen."))
        if e["paid"]:
            abort(400, _("Der Auftrag ist schon bezahlt. Bitte schreib der Werkstatt einen Kommentar."))
        name = g.user["name"]
        notify_workshop(con, e, lambda: _("{name} hat einen Auftrag gelöscht", name=name), url=public("index"))
        refund(con, link_id)   # falls doch etwas abgebucht war; das Kontobuch selbst bleibt vollständig
        drop_files(parts_of(con, link_id))
        for gc in con.execute("SELECT file FROM gcodes WHERE link_id = ?", (link_id,)).fetchall():
            drop_gcode(gc["file"])
        for img in (e["image"], e["photo"], e["video"]):
            drop_image(img)
        for table in ("parts", "gcodes", "comments", "status_log", "windows", "note_log", "usage"):
            con.execute(f"DELETE FROM {table} WHERE link_id = ?", (link_id,))
        con.execute("DELETE FROM links WHERE id = ?", (link_id,))
    return redirect(url_for("index"))


@app.post("/entry/<int:link_id>/resubmit")
def resubmit(link_id):
    """Abgelehnten Auftrag mit anderem Filament als neuen Auftrag übernehmen.
    Datei und Vorschaubild ziehen um (nichts liegt doppelt auf der Platte)."""
    with db() as con:
        old = get_entry(con, link_id)
        if not can_resubmit(old):
            abort(400)
        choice = parse_choice(con, request.form.get("choice"))
        if not choice:
            abort(400, _("Bitte Filament und Farbe auswählen."))
        if err := limit_error(con):
            abort(400, err)
        filament, color, color_hex = choice
        new_id = insert(con, title=old["title"], url=old["url"], site=old["site"], file=old["file"],
                        file_name=old["file_name"], size=old["size"], dims=old["dims"], volume=old["volume"],
                        qty=parse_qty(request.form), filament=filament, color=color, color_hex=color_hex,
                        requestor_note=old["requestor_note"])
        con.execute("UPDATE parts SET link_id = ? WHERE link_id = ?", (new_id, link_id))
        con.execute("UPDATE note_log SET link_id = ? WHERE link_id = ?", (new_id, link_id))   # Verlauf zieht mit um
        settle(con, new_id)
        image = None
        source = confined_path(IMAGES, old["image"])
        if source and "." in old["image"]:
            candidate = f"{new_id}-{secrets.token_hex(4)}.{old['image'].rsplit('.', 1)[1]}"
            target = confined_path(IMAGES, candidate)
            if target:
                os.replace(source, target)
                image = candidate
        con.execute("UPDATE links SET image = ? WHERE id = ?", (image, new_id))
        con.execute("UPDATE links SET file = NULL, size = 0, image = NULL, successor = ? WHERE id = ?",
                    (new_id, link_id))
    return redirect(url_for("entry", link_id=new_id))


def repeat_color_available(con, order):
    match = con.execute(
        "SELECT c.bambuddy_stock IS 'shadowed' OR (c.bambuddy_stock IS 'missing' AND NOT c.spoolman_has_stock) "
        "FROM colors c JOIN filaments f ON f.id = c.filament_id "
        "WHERE f.name = ? AND c.name = ? AND c.hex = ? ORDER BY 1 LIMIT 1",
        (order["filament"], order["color"], order["color_hex"])).fetchone()
    return match is None or not match[0]


@app.post("/entry/<int:link_id>/repeat")
def repeat(link_id):
    """Gedruckten Auftrag noch einmal bestellen: neuer Auftrag mit Kopie von Datei und Bild."""
    with db() as con:
        old = get_entry(con, link_id)
        if not (owns(old) and old["status"] in PRINTED):
            abort(400)
        if not repeat_color_available(con, old):
            abort(400, _("Die gewählte Filamentfarbe ist nicht mehr verfügbar."))
        if err := limit_error(con, old["size"] if old["file"] else 0):
            abort(400, err)
        parts = [dict(p) for p in parts_of(con, link_id)]
        for p in parts:
            name = secrets.token_hex(16) + "." + kind(p)
            shutil.copyfile(os.path.join(MODELS, p["file"]), os.path.join(MODELS, name))
            p["file"] = name
        file = parts[0]["file"] if parts else None
        new_id = insert(con, title=old["title"], url=old["url"], site=old["site"], file=file,
                        file_name=old["file_name"], size=old["size"] if file else 0, dims=old["dims"],
                        volume=old["volume"], qty=parse_qty(request.form), filament=old["filament"],
                        color=old["color"], color_hex=old["color_hex"], requestor_note=old["requestor_note"])
        for p in parts:
            add_part(con, new_id, p)
            con.execute("UPDATE parts SET priced = ? WHERE id = last_insert_rowid()", (p["priced"],))
        if parts:
            sync_parts(con, new_id)
            settle(con, new_id)
        if old["image"]:
            with open(os.path.join(IMAGES, old["image"]), "rb") as f:
                save_image(con, new_id, f.read(), old["image"].rsplit(".", 1)[1])
    return redirect(url_for("entry", link_id=new_id))


@app.post("/entry/<int:link_id>/photo")
def save_photo(link_id):
    """Foto vom fertigen Druck; der Freund sieht es im Auftrag und bekommt es mit der Mail „Gedruckt“."""
    f = request.files.get("photo")
    data = f.read(MAX_IMAGE + 1) if f else b""
    ext = image_ext(data)
    if not ext or len(data) > MAX_IMAGE:
        abort(400, _("Nur JPG, PNG, GIF oder WebP bis 5 MB."))
    with db() as con:
        store_photo(con, link_id, data, ext)
    return redirect(url_for("entry", link_id=link_id))


def windows_of(con, link_id):
    return con.execute("SELECT * FROM windows WHERE link_id = ? ORDER BY day, start, id", (link_id,)).fetchall()


def window_label(w):
    """'JJJJ-MM-TT' und 'HH:MM' → 'TT.MM.JJJJ, HH:MM–HH:MM'."""
    y, m, d = w["day"].split("-")
    return f"{d}.{m}.{y}, {w['start']}–{w['end']}"


def parse_windows():
    """2 bis 4 volle Zeilen aus dem Formular. Leere Zeilen fallen weg, sonst 400."""
    days, starts, ends = (request.form.getlist(k) for k in ("day", "start", "end"))
    rows, today = [], date.today()
    for i in range(max(len(days), len(starts), len(ends))):
        day = (days[i] if i < len(days) else "").strip()
        start = (starts[i] if i < len(starts) else "").strip()
        end = (ends[i] if i < len(ends) else "").strip()
        if not day and not start and not end:
            continue
        try:
            when = date.fromisoformat(day) if DATE_RE.match(day) else None
        except ValueError:
            when = None
        if when is None or not TIME_RE.match(start) or not TIME_RE.match(end):
            abort(400, _("Bitte ein gültiges Datum und eine Uhrzeit eintragen."))
        if when < today:
            abort(400, _("Das Datum liegt in der Vergangenheit."))
        if (when - today).days > WINDOW_DAYS:
            abort(400, _("Das Datum liegt zu weit in der Zukunft."))
        if end <= start:
            abort(400, _("Das Ende muss nach dem Anfang liegen."))
        rows.append((day, start, end))
    if not 2 <= len(rows) <= 4:
        abort(400, _("Bitte zwei bis vier Zeitfenster eintragen."))
    if len(rows) != len(set(rows)):
        abort(400, _("Jedes Zeitfenster nur einmal."))
    return rows


@app.post("/entry/<int:link_id>/windows")
def propose_windows(link_id):
    """Werkstatt schlägt 2 bis 4 Abholzeiten vor. Aus „gedruckt“ wird „abholung“, vorhandene Zeiten werden ersetzt."""
    rows = parse_windows()
    with db() as con:
        e = get_entry(con, link_id)
        if not e["user_id"]:
            abort(400, _("Abholung geht nur bei einem Auftrag mit Freund."))
        if e["status"] not in ("gedruckt", "abholung"):
            abort(400, _("Zeiten lassen sich jetzt nicht vorschlagen."))
        if e["status"] == "gedruckt" and e["deal"] in DEAL_OPEN:
            abort(400, _("Der Preis ist noch nicht abgemacht."))
        con.execute("DELETE FROM windows WHERE link_id = ?", (link_id,))
        con.executemany("INSERT INTO windows (link_id, day, start, end) VALUES (?, ?, ?, ?)",
                        [(link_id, day, start, end) for day, start, end in rows])
        if e["status"] == "gedruckt":
            con.execute("UPDATE links SET status = 'abholung', archived = NULL WHERE id = ?", (link_id,))
            log_status(con, link_id, "abholung")
            settle(con, link_id)
            if needs_pay(con, get_entry(con, link_id)):   # abort macht die neuen Zeiten rückgängig
                abort(400, _("Noch nicht bezahlt: Erst die Zahlung bestätigen, das Guthaben aufladen oder einen Preis festlegen."))
            emit(con, "order.status", link_id)
        notify(con, get_entry(con, link_id))
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/window")
def choose_window(link_id):
    """Der Auftraggeber wählt eines der vorgeschlagenen Fenster. Die Werkstatt bekommt Mail und ntfy."""
    if g.admin:
        abort(403)
    with db() as con:
        e = get_entry(con, link_id)
        if e["status"] != "abholung":
            abort(400, _("Diese Aktion ist hier nicht möglich."))
        row = con.execute("SELECT * FROM windows WHERE id = ? AND link_id = ?",
                          (request.form.get("window", ""), link_id)).fetchone()
        if not row:
            abort(400, _("Diese Aktion ist hier nicht möglich."))
        if not row["chosen"]:
            con.execute("UPDATE windows SET chosen = 0 WHERE link_id = ?", (link_id,))
            con.execute("UPDATE windows SET chosen = 1 WHERE id = ?", (row["id"],))
            when, name = window_label(row), g.user["name"]
            notify_workshop(con, e, lambda: _("{name} hat einen Abholtermin gewählt.", name=name), comment=when)
    return redirect(url_for("entry", link_id=link_id))


def store_photo(con, link_id, data, ext):
    old = get_entry(con, link_id)["photo"]
    name = f"{link_id}-foto-{secrets.token_hex(4)}.{ext}"   # neuer Name: Browser zeigen nicht das alte Bild
    with open(os.path.join(IMAGES, name), "wb") as out:
        out.write(data)
    con.execute("UPDATE links SET photo = ? WHERE id = ?", (name, link_id))
    if old:
        drop_image(old)


def apply_status(con, old, status, reason="", tracking=None):
    """Status eines Auftrags setzen (Oberfläche und API): Preis-, Zahlungs- und Guthaben-Regeln, Verlauf, Meldung an den Freund.
    Wirft ValueError mit Text; der Aufrufer bricht dann ab, damit with db() alles zurückrollt."""
    link_id = old["id"]
    if old["deal"] in DEAL_OPEN and status in ("geplant",) + PRINTED:
        raise ValueError(_("Der Preis ist noch nicht abgemacht."))
    if old["status"] == "abholung" and status == "abgeholt" and not con.execute(
            "SELECT 1 FROM windows WHERE link_id = ? AND chosen = 1", (link_id,)).fetchone():
        raise ValueError(_("Der Freund hat noch keinen Termin gewählt."))
    con.execute("UPDATE links SET status = ?, reason = ? WHERE id = ?", (status, reason or None, link_id))
    if status in ("unterwegs", "zugestellt") and tracking is not None:   # vor der Mail speichern
        con.execute("UPDATE links SET tracking = ? WHERE id = ?", (tracking.strip()[:200] or None, link_id))
    row = lambda: con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
    if status == "abgelehnt":
        refund(con, link_id)
    else:
        settle(con, link_id)
        if status in ("geplant",) + PRINTED and needs_pay(con, row()):
            raise ValueError(_("Noch nicht bezahlt: Erst die Zahlung bestätigen, das Guthaben aufladen oder einen Preis festlegen."))
    if old["status"] in ("abholung", "abgeholt") and status not in ("abholung", "abgeholt"):
        con.execute("DELETE FROM windows WHERE link_id = ?", (link_id,))
    if old["status"] != status:
        con.execute("UPDATE links SET archived = NULL, print_state = NULL, print_state_at = NULL, print_note = NULL "
                    "WHERE id = ?", (link_id,))   # Frist beginnt neu; ein gemeldeter Druckstand gilt nur im alten Status
        log_status(con, link_id, status)
        notify(con, row())
        emit(con, "order.status", link_id)


@app.post("/entry/<int:link_id>/status")
def set_status(link_id):
    # Status kommt vom Status-Knopf oder (bei den Ablehnungs-Knöpfen) aus der Adresse
    status = request.form.get("status") or request.args.get("status")
    if status not in STATUSES:
        abort(400)
    if status == "abholung":   # nur über das Formular, dort liegen die Zeiten
        abort(400, _("Bitte die Zeiten über das Formular vorschlagen."))
    reason = ""
    if status == "abgelehnt":
        reason = request.form.get("reason", "").strip()
        if reason not in REASONS:   # Freitext
            reason = (request.form.get("free") or reason).strip()[:300]
    with db() as con:
        try:
            apply_status(con, get_entry(con, link_id), status, reason, request.form.get("tracking"))
        except ValueError as err:   # abort rollt alles zurück
            abort(400, str(err))
    return redirect(url_for("entry", link_id=link_id))


# --- Schnittstelle (API) mit Token: /api/v1/… ------------------------------------------------------------------
# Eigener Weg neben der Anmeldung: nur der Header „Authorization: Bearer ppp_…“ zählt, nie Cookie, Sitzung oder Adresse.
# Darum entfällt hier der CSRF-Schutz, und ein Token darf nur, was seine Berechtigungen (scopes) erlauben.
# Berechtigungen: orders:read = Aufträge und Verbrauch lesen; orders:write = Auftragsstatus setzen und gemessenen Verbrauch melden.
API_SCOPES = {"orders:read": "Aufträge und Verbrauch lesen", "orders:write": "Status und Verbrauch melden",
              "orders:create": "Aufträge anlegen (für einen Freund oder die Werkstatt)"}
API_STATUSES = ("geplant", "druckt", "fehlgeschlagen", "gedruckt")   # was ein Drucker melden darf; druckt und fehlgeschlagen sind nur ein Druckstand (Status bleibt geplant)
API_MAX_USED = 20


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()   # 256 Bit Zufall: ein schneller Hash genügt


def api_error(code, text):
    return jsonify(error=text), code


def api_gate():
    """Vor jeder Anfrage unter /api/v1/: Demo und Token prüfen. Gibt bei Fehler die Antwort zurück, sonst None."""
    g.user, g.admin, g.lang, g.api = None, False, "en", None
    if DEMO:
        return api_error(403, "The API is disabled in the demo.")
    auth = request.headers.get("Authorization", "")
    token = auth[7:].strip() if auth[:7].lower() == "bearer " else ""
    with db() as con:
        row = con.execute("SELECT * FROM api_tokens WHERE hash = ? AND active = 1", (token_hash(token),)).fetchone() if token else None
        if not row:
            return api_error(401, "Missing or invalid token.")
        g.api = row
        con.execute("UPDATE api_tokens SET last_used = ? WHERE id = ?", (now(con), row["id"]))
    if request.method == "POST" and request.endpoint not in SLOW:
        WRITE.acquire()
        g.locked = True


def api_scope(scope):
    """Nur Tokens mit dieser Berechtigung."""
    def wrap(view):
        @functools.wraps(view)
        def inner(*a, **kw):
            if scope not in (g.api["scopes"] or "").split():
                return api_error(403, f"The token lacks the scope {scope}.")
            return view(*a, **kw)
        return inner
    return wrap


def api_used(data):
    """Prüft die Liste „used“ aus der Anfrage; liefert (Zeilen, Fehlertext)."""
    used = data.get("used")
    if used is None:
        return None, None
    if not isinstance(used, list) or len(used) > API_MAX_USED:
        return None, f"used must be a list of at most {API_MAX_USED} entries."
    rows = []
    for u in used:
        fil, col, grams = (u.get("filament"), u.get("color"), u.get("grams")) if isinstance(u, dict) else (None,) * 3
        if (not isinstance(fil, str) or not fil.strip() or (col is not None and not isinstance(col, str))
                or isinstance(grams, bool) or not isinstance(grams, (int, float)) or not 0 < grams <= 100_000):
            return None, "Each entry in used needs filament (text), grams (number above 0) and optionally color (text)."
        rows.append((fil.strip()[:60], (col or "").strip()[:60] or None, float(grams)))
    return rows, None


def order_json(con, e):
    """Ein Auftrag für die Schnittstelle. Bewusst ohne E-Mail, interne Notiz und Zahlungsdetails."""
    owner = con.execute("SELECT name FROM users WHERE id = ?", (e["user_id"],)).fetchone() if e["user_id"] else None
    return {"id": e["id"], "title": e["title"], "url": e["url"] or None, "status": e["status"],
            "user": owner["name"] if owner else None, "filament": e["filament"], "color": e["color"],
            "qty": e["qty"] or 1, "print_file": e["print_file"], "note": e["requestor_note"], "created": iso_at(e["created"]),
            "print_state": e["print_state"], "print_state_at": iso_at(e["print_state_at"]), "print_note": e["print_note"],
            "used": [dict(u) for u in usage_of(con, e["id"])], "wasted": [dict(u) for u in usage_of(con, e["id"], 1)]}


def iso_at(s):
    """Zeitpunkt aus der Datenbank ('TT.MM.JJJJ HH:MM', Ortszeit) → '2026-12-23T14:18'; unbekanntes Format bleibt."""
    return d.isoformat(timespec="minutes") if (d := parse_at(s)) else s


@app.get("/api/v1/usage")
@api_scope("orders:read")
def api_usage():
    """Der gesamte gemessene Verbrauch, auch Fehldrucke (failed), für Programme, die das Filament führen.
    ?after=<ID> und ?limit=1…500 (Standard 100). Wird ein Verbrauch später neu gemeldet, entstehen neue Zeilen:
    maßgeblich ist je Auftrag der Stand von GET /orders/{id}."""
    limit, after = request.args.get("limit", "100"), request.args.get("after", "0")
    if not (limit.isdigit() and after.isdigit() and 1 <= int(limit) <= 500):
        return api_error(400, "limit must be 1 to 500 and after a number.")
    with db() as con:
        rows = con.execute("SELECT id, link_id AS order_id, filament, color, grams, failed, at FROM usage WHERE id > ? "
                           "ORDER BY id LIMIT ?", (int(after), int(limit))).fetchall()
    return jsonify(usage=[{**dict(r), "failed": bool(r["failed"]), "at": iso_at(r["at"])} for r in rows])


def api_choice(con, filament, color):
    """Filament und Farbe per Name → (Filament, Farbe, Hex) wie die Auswahl im Formular; None, wenn es das nicht (mehr) gibt.
    Ohne Farbe oder mit „Random“ entscheidet die Werkstatt."""
    f = con.execute("SELECT id FROM filaments WHERE name = ? COLLATE NOCASE", (filament.strip(),)).fetchone()
    if not f:
        return None
    if not color or color.strip().lower() == RANDOM.lower():
        return parse_choice(con, f"r:{f['id']}")
    c = con.execute("SELECT id FROM colors WHERE filament_id = ? AND name = ? COLLATE NOCASE", (f["id"], color.strip())).fetchone()
    return parse_choice(con, f"c:{c['id']}") if c else None


@app.post("/api/v1/orders")
@api_scope("orders:create")
def api_create_order():
    """Auftrag anlegen, nur per Link. Ohne url ist es ein Platzhalter: Die Werkstatt hängt die Datei später selbst an.
    „user“ = Benutzername des Freundes; ohne user gehört der Auftrag der Werkstatt. Es gelten dieselben Regeln wie im Formular
    (Filament und Farbe müssen vorrätig sein, Kontingent des Freundes), eine Meldung an die Werkstatt inklusive."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return api_error(400, "The body must be a JSON object.")
    text = {k: data.get(k) for k in ("url", "title", "filament", "color", "requestor_note", "user")}
    if any(v is not None and not isinstance(v, str) for v in text.values()):
        return api_error(400, "url, title, filament, color, requestor_note and user must be text.")
    url, title = (text["url"] or "").strip()[:2000], (text["title"] or "").strip()[:200]
    qty = data.get("qty", 1)
    if isinstance(qty, bool) or not isinstance(qty, int) or not 1 <= qty <= MAX_QTY:
        return api_error(400, f"qty must be a whole number from 1 to {MAX_QTY}.")
    if url and not valid_http_url(url):
        return api_error(400, "url must start with http:// or https://.")
    if not url and not title:
        return api_error(400, "Give a url, or a title for a placeholder order.")
    p = preview(url, preview_creds_now()) if url else {"title": None, "site": None, "image": None, "error": None}
    with WRITE, db() as con:
        if text["user"]:
            g.user = con.execute("SELECT * FROM users WHERE name = ? COLLATE NOCASE AND active = 1", (text["user"].strip(),)).fetchone()
            if not g.user:
                return api_error(404, "No such friend.")
        g.admin = g.user is None   # ohne Freund: Auftrag der Werkstatt
        choice = api_choice(con, text["filament"], text["color"]) if text["filament"] else None
        if text["filament"] and not choice:
            return api_error(400, "This filament and color are not available.")
        if not choice and con.execute("SELECT 1 FROM filaments").fetchone():
            return api_error(400, "filament is required.")
        if err := limit_error(con):
            return api_error(409, err)
        filament, color, color_hex = choice or (None, None, None)
        link_id = insert(con, title=title or p["title"] or (domain(url) if url else ""), url=url, site=p["site"],
                         filament=filament, color=color, color_hex=color_hex, qty=qty,
                         requestor_note=(text["requestor_note"] or "").strip()[:2000] or None)
        if p["image"]:
            save_image(con, link_id, *p["image"])
        r = jsonify(order_json(con, con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()))
    r.status_code = 201
    return r


@app.get("/api/v1/orders")
@api_scope("orders:read")
def api_orders():
    """Aufträge, älteste zuerst. ?status=geplant, ?limit=1…200 (Standard 50), ?after=<ID> für die nächste Seite."""
    status, limit, after = request.args.get("status"), request.args.get("limit", "50"), request.args.get("after", "0")
    if status is not None and status not in STATUSES:
        return api_error(400, "status must be one of: " + ", ".join(STATUSES) + ".")
    if not (limit.isdigit() and after.isdigit() and 1 <= int(limit) <= 200):
        return api_error(400, "limit must be 1 to 200 and after a number.")
    with db() as con:
        rows = con.execute("SELECT * FROM links WHERE id > ?" + (" AND status = ?" if status else "") + " ORDER BY id LIMIT ?",
                           (int(after), *([status] if status else []), int(limit))).fetchall()
        return jsonify(orders=[order_json(con, e) for e in rows])


@app.get("/api/v1/orders/<int:link_id>")
@api_scope("orders:read")
def api_order(link_id):
    with db() as con:
        e = con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
        return jsonify(order_json(con, e)) if e else api_error(404, "No such order.")


@app.post("/api/v1/orders/status")
@app.post("/api/v1/orders/<int:link_id>/status")
@api_scope("orders:write")
def api_order_status(link_id=None):
    """Status setzen und optional den gemessenen Verbrauch ablegen. Der Auftrag kommt per ID in der Adresse oder per
    „file“ (Dateiname des G-codes): dann zählt der einzige Auftrag im Status „geplant“ mit diesem Namen."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return api_error(400, "The body must be a JSON object.")
    status = data.get("status")
    if status not in API_STATUSES:
        return api_error(400, "status must be one of: " + ", ".join(API_STATUSES) + ".")
    rows, err = api_used(data)
    reason = data.get("reason")
    if err or (reason is not None and not isinstance(reason, str)):
        return api_error(400, err or "reason must be text.")
    if rows and status == "druckt":
        return api_error(400, "used is not allowed with druckt; report it with gedruckt or fehlgeschlagen.")
    try:
        with db() as con:
            if link_id is None:
                name = data.get("file")
                if not isinstance(name, str) or not name.strip():
                    return api_error(400, "Give the order in the URL or file in the body.")
                found = con.execute("SELECT * FROM links WHERE status = 'geplant' AND print_file = ?", (name.strip(),)).fetchall()
                if len(found) != 1:
                    return api_error(404 if not found else 409, "No planned order has this file." if not found
                                     else "More than one planned order has this file; use the ID.")
                old = found[0]
            elif not (old := con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()):
                return api_error(404, "No such order.")
            if old["status"] in ("abgelehnt", "abholung", "abgeholt", "unterwegs", "zugestellt") or (old["status"] == "gedruckt" and status != "gedruckt"):
                return api_error(409, "The order is already " + old["status"] + ".")
            failed, at = status == "fehlgeschlagen", now(con)
            if rows is not None:   # vor dem Status, damit schon die Statusmail den gemessenen Wert zeigt
                if not failed:   # ersetzt Früheres; Fehldrucke kommen dazu, jeder Versuch verbraucht für sich
                    con.execute("DELETE FROM usage WHERE link_id = ? AND failed = 0", (old["id"],))
                con.executemany("INSERT INTO usage (link_id, filament, color, grams, failed, at) VALUES (?, ?, ?, ?, ?, ?)",
                                [(old["id"], *r, int(failed), at) for r in rows])
            if status in ("druckt", "fehlgeschlagen"):   # nur ein Druckstand, der Status bleibt „geplant“
                if old["status"] == "neu":
                    apply_status(con, old, "geplant")
                note = (reason or "").strip()[:300] or None if failed else None
                con.execute("UPDATE links SET print_state = ?, print_state_at = ?, print_note = ? WHERE id = ?",
                            (status, at, note, old["id"]))
                emit(con, "order.print_state", old["id"])
                if failed:
                    notify_workshop(con, con.execute("SELECT * FROM links WHERE id = ?", (old["id"],)).fetchone(),
                                    lambda: _("Druck fehlgeschlagen"), note)
            else:
                apply_status(con, old, status)
            return jsonify(order_json(con, con.execute("SELECT * FROM links WHERE id = ?", (old["id"],)).fetchone()))
    except ValueError:   # Preis offen oder nicht bezahlt: with db() hat zurückgerollt; fester Text, nie der Text einer Ausnahme
        return api_error(409, "The price is not agreed yet or the order is not paid yet.")


# --- Webhooks: die App meldet sich bei einer Adresse der Werkstatt (z. B. Home Assistant) ----------------------
# Jede Meldung wandert erst in die Tabelle webhook_queue (in derselben Speicherung wie der Auftrag) und wird von einem
# Hintergrund-Thread zugestellt, bei Fehlern mehrfach über rund 22 Stunden, auch nach einem Neustart.
# Signatur: X-PPP-Signature = sha256=HMAC(Geheimnis, "<X-PPP-Timestamp>.<Inhalt>"). Wie ntfy ohne SSRF-Sperre und ohne
# Weiterleitungen: Die Adresse setzt nur die Werkstatt, und Home Assistant steht meist im Heimnetz.
# ponytail: ein Thread, eine Adresse; mehrere Empfänger, falls je gebraucht. Die Reihenfolge ist bei Wiederholungen nicht
# garantiert (jede Meldung trägt „at“).
WEBHOOK_EVENTS = ("order.created", "order.status", "order.print_state", "order.comment")
WEBHOOK_DELAYS = (30, 300, 1800, 7200, 21600, 43200)   # Wartezeit nach dem 1. bis 6. Fehlschlag, danach gilt die Meldung als verloren
_hook = {"thread": None, "booted": False}


def emit(con, event, link_id, **extra):
    """Meldung vormerken, wenn eine Webhook-Adresse da ist und die Werkstatt das Ereignis angehakt hat."""
    if not text_setting(con, "webhook_url") or event not in text_setting(con, "webhook_events").split():
        return
    e = con.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
    body = json.dumps({"event": event, "at": iso_at(now(con)), "order": order_json(con, e), **extra}, ensure_ascii=False)
    con.execute("INSERT INTO webhook_queue (event, body, created, next_at) VALUES (?, ?, ?, ?)", (event, body, now(con), time.time()))
    start_webhook_worker()


def webhook_post(url, secret, event, body, delivery):
    """Eine Zustellung; gibt None oder die Fehlermeldung zurück."""
    stamp = str(int(time.time()))
    sig = hmac.new(secret.encode(), f"{stamp}.{body}".encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=body.encode(), method="POST", headers={
        "Content-Type": "application/json", "User-Agent": "PleasePrintit", "X-PPP-Event": event,
        "X-PPP-Delivery": str(delivery), "X-PPP-Timestamp": stamp, "X-PPP-Signature": "sha256=" + sig})
    try:
        with ntfy._open(req, timeout=10) as r:
            r.read(1024)
        return None
    except (OSError, ValueError) as err:   # URLError/HTTPError sind OSError
        return str(err.reason if isinstance(err, URLError) and not isinstance(err, HTTPError) else err)[:200]


def webhook_run_once():
    """Alles zustellen, was fällig ist; gibt die Zahl der Versuche zurück."""
    with db() as con:
        url, secret = text_setting(con, "webhook_url"), secret_state(con, "WEBHOOK_SECRET")[0]
        due = con.execute("SELECT * FROM webhook_queue WHERE state = 'open' AND next_at <= ? ORDER BY id LIMIT 20",
                          (time.time(),)).fetchall() if url and secret else []
        con.execute("DELETE FROM webhook_queue WHERE state != 'open' AND next_at < ?", (time.time() - 7 * 86400,))
    for row in due:
        err = webhook_post(url, secret, row["event"], row["body"], row["id"])
        tries = row["tries"] + 1
        with db() as con:
            if not err:
                con.execute("UPDATE webhook_queue SET state = 'sent', tries = ?, error = NULL, next_at = ? WHERE id = ?",
                            (tries, time.time(), row["id"]))
            elif tries > len(WEBHOOK_DELAYS):
                con.execute("UPDATE webhook_queue SET state = 'dead', tries = ?, error = ?, next_at = ? WHERE id = ?",
                            (tries, err, time.time(), row["id"]))
            else:
                con.execute("UPDATE webhook_queue SET tries = ?, error = ?, next_at = ? WHERE id = ?",
                            (tries, err, time.time() + WEBHOOK_DELAYS[tries - 1], row["id"]))
    return len(due)


def webhook_loop():
    while True:
        try:
            webhook_run_once()
        except Exception:   # der Thread darf nie sterben
            app.logger.exception("Webhook-Zustellung")
        time.sleep(15)


def start_webhook_worker():
    if app.config.get("WEBHOOK_WORKER", True) and not (_hook["thread"] and _hook["thread"].is_alive()):
        _hook["thread"] = threading.Thread(target=webhook_loop, daemon=True)
        _hook["thread"].start()


# --- Wartung der Drucker (nur Werkstatt) ---------------------------------------

MAX_DAYS = 3650
_maintenance = {"thread": None}


def maintenance_tasks(con):
    """Alle Aufgaben mit Fälligkeit; left = Tage bis dahin, 0 oder weniger = fällig."""
    today = date.today()
    tasks = []
    for r in con.execute("SELECT * FROM maintenance ORDER BY printer COLLATE NOCASE, id"):
        last = date.fromisoformat(r["last"])
        due = last + timedelta(days=r["days"])
        tasks.append({**dict(r), "last": last, "due": due, "left": (due - today).days})
    return tasks


def maintenance_remind(con):
    """Eine Meldung an die Werkstatt für alles, was neu fällig ist; jede Aufgabe nur einmal je Fälligkeit."""
    due = [x for x in maintenance_tasks(con) if x["left"] <= 0 and not x["reminded"] and not x["muted"]]
    if not due:
        return 0
    con.executemany("UPDATE maintenance SET reminded = 1 WHERE id = ?", [(x["id"],) for x in due])
    lang = text_setting(con, "notify_lang")
    with in_lang(lang):
        title = _("Wartung fällig")
        body = "\n".join(f"{x['printer']}: {x['task']}" for x in due)
        link = public("maintenance_page")
        to = text_setting(con, "notify_email")
        if to and mail.configured() and not text_setting(con, "notify_mute"):
            mail.send(build_mail(to, title, f"{body}\n\n{link}", lambda cid: str(
                Markup('<p>{}</p><p style="white-space:pre-line">{}</p><p><a href="{}">{}</a></p>')
                .format(title, body, link, _("Wartung")))))
    msg = {"title": title, "message": body, "tags": ["wrench"], **({"click": link} if PUBLIC_URL else {})}
    topic = text_setting(con, "ntfy_url")
    if topic and not text_setting(con, "ntfy_mute"):
        ntfy.send(topic, secret_state(con, "NTFY_TOKEN")[0], msg)
    if not text_setting(con, "push_mute"):
        push_to(con, None, lambda: {**msg, "click": link})
    return len(due)


def maintenance_loop():
    while True:
        try:
            if time.localtime().tm_hour >= 8:   # niemand will nachts geweckt werden
                with app.test_request_context(base_url=PUBLIC_URL or "http://localhost"), WRITE, db() as con:
                    maintenance_remind(con)
        except Exception:   # der Thread darf nie sterben
            app.logger.exception("Wartungs-Erinnerung")
        time.sleep(3600)


def start_maintenance_worker():
    if app.config.get("MAINTENANCE_WORKER", True) and not (_maintenance["thread"] and _maintenance["thread"].is_alive()):
        _maintenance["thread"] = threading.Thread(target=maintenance_loop, daemon=True)
        _maintenance["thread"].start()


def form_days():
    v = request.form.get("days", "").strip()
    days = parse_id(v)
    if not days or days > MAX_DAYS:
        abort(400, _("Das Intervall muss zwischen 1 und {n} Tagen liegen.", n=MAX_DAYS))
    return days


def form_done_date():
    """Datum aus dem Formular; leer = heute, Zukunft oder Unsinn = Fehlerseite."""
    v = request.form.get("last", "").strip()
    try:
        day = date.fromisoformat(v) if v else date.today()
    except ValueError:
        day = None
    if not day or day > date.today() or day.year < 2000:
        abort(400, _("Das Datum ist ungültig oder liegt in der Zukunft."))
    return day.isoformat()


def back_to_maintenance(printer=None):
    """Zurück zur Liste, mit dem Drucker-Filter, den man gerade eingestellt hatte."""
    return redirect(url_for("maintenance_page", drucker=printer or request.args.get("drucker") or None))


@app.get("/wartung")
def maintenance_page():
    with db() as con:
        tasks = maintenance_tasks(con)
        log = con.execute("SELECT * FROM maintenance_log ORDER BY done DESC, id DESC LIMIT 30").fetchall()
    counts = Counter(x["printer"] for x in tasks)
    active = request.args.get("drucker") if request.args.get("drucker") in counts else None
    if active:
        tasks = [x for x in tasks if x["printer"] == active]
    # „Steht an“: höchstens 7 Tage vorher, bei kurzen Intervallen erst ab der Hälfte, sonst wäre Wöchentliches nie erledigt
    groups = {"late": [], "soon": [], "done": []}
    for x in sorted(tasks, key=lambda x: x["left"]):
        key = "late" if x["left"] <= 0 else "soon" if x["left"] <= min(7, x["days"] // 2) else "done"
        groups[key].append(x)
    return render_template("maintenance.html", presets=PRESETS, groups=groups, printers=sorted(counts, key=str.lower), counts=counts, active=active, today=date.today().isoformat(), max_days=MAX_DAYS,
                           log=[{**dict(r), "done": date.fromisoformat(r["done"])} for r in log])


@app.post("/wartung")
def add_maintenance():
    printer, task = (" ".join(request.form.get(k, "").split()) for k in ("printer", "task"))
    if not 0 < len(printer) <= 40 or not 0 < len(task) <= 100:
        abort(400, _("Bitte Drucker und Aufgabe angeben."))
    days, last = form_days(), form_done_date()
    with db() as con:
        con.execute("INSERT INTO maintenance (printer, task, days, last) VALUES (?, ?, ?, ?)", (printer, task, days, last))
    start_maintenance_worker()
    return back_to_maintenance(printer)


def load_presets(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "wartung-vorgaben.csv")):
    """Richtwerte je Modell: {Hersteller: {Modell: [Tage je Aufgabe]}}. Die Spalten stehen in der Reihenfolge von
    preset_tasks(); leer oder 0 = beim Modell nicht vorhanden. Excel speichert mit Komma oder Semikolon."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    rows = csv.reader(io.StringIO(text), delimiter=";" if ";" in text.partition("\n")[0] else ",")
    next(rows)
    presets = {}
    for row in rows:
        if len(row) > 2:
            presets.setdefault(row[0], {})[row[1]] = [min(parse_id(v.strip()) or 0, MAX_DAYS) for v in row[2:11]]
    return presets


def preset_tasks():
    return (_("X-Achse reinigen und schmieren"), _("Y-Achse reinigen und schmieren"), _("Z-Spindeln reinigen und schmieren"),
            _("Riemenspannung prüfen"), _("Düse prüfen"), _("Extruderzahnrad reinigen"), _("Lüfter reinigen"),
            _("Filter wechseln"), _("Druckbett reinigen"))


PRESETS = load_presets()


@app.post("/wartung/vorlage")
def preset_maintenance():
    brand, _sep, model = request.form.get("model", "").partition("|")
    days = PRESETS.get(brand, {}).get(model) or abort(400, _("Bitte ein Druckermodell wählen."))
    printer = " ".join(request.form.get("printer", "").split())[:40] or f"{brand} {model}"[:40]
    with db() as con:
        for task, every in zip(preset_tasks(), days):
            if every and not con.execute("SELECT 1 FROM maintenance WHERE printer = ? AND task = ?", (printer, task)).fetchone():
                con.execute("INSERT INTO maintenance (printer, task, days, last) VALUES (?, ?, ?, ?)",
                            (printer, task, every, date.today().isoformat()))
    start_maintenance_worker()
    return back_to_maintenance(printer)


@app.post("/wartung/<int:task_id>/erledigt")
def done_maintenance(task_id):
    with db() as con:
        x = con.execute("SELECT * FROM maintenance WHERE id = ?", (task_id,)).fetchone() or abort(404)
        today = date.today().isoformat()
        con.execute("UPDATE maintenance SET last = ?, reminded = 0 WHERE id = ?", (today, task_id))
        con.execute("INSERT INTO maintenance_log (printer, task, done, note) VALUES (?, ?, ?, ?)",
                    (x["printer"], x["task"], today, request.form.get("note", "").strip()[:200]))
    return back_to_maintenance()


@app.post("/wartung/<int:task_id>")
def edit_maintenance(task_id):
    days, last = form_days(), form_done_date()
    with db() as con:
        if not con.execute("UPDATE maintenance SET days = ?, last = ?, reminded = 0 WHERE id = ?",
                           (days, last, task_id)).rowcount:
            abort(404)
    return back_to_maintenance()


@app.post("/wartung/<int:task_id>/stumm")
def mute_maintenance(task_id):
    """Keine Erinnerung für diese Aufgabe; in der Liste bleibt sie, wie sie ist."""
    with db() as con:
        if not con.execute("UPDATE maintenance SET muted = 1 - muted WHERE id = ?", (task_id,)).rowcount:
            abort(404)
    return back_to_maintenance()


@app.post("/wartung/<int:task_id>/loeschen")
def delete_maintenance(task_id):
    with db() as con:
        con.execute("DELETE FROM maintenance WHERE id = ?", (task_id,))
    return back_to_maintenance()


@app.post("/wartung/drucker/loeschen")
def delete_printer_tasks():
    """Alle Aufgaben eines Druckers; der Verlauf bleibt."""
    with db() as con:
        con.execute("DELETE FROM maintenance WHERE printer = ?", (request.form.get("printer", ""),))
    return redirect(url_for("maintenance_page"))


@app.post("/settings/webhook")
def save_webhook():
    url = request.form.get("webhook_url", "").strip()[:500]
    if url and (not valid_http_url(url) or urlparse(url).username):
        abort(400, _("Das sieht nicht wie eine Webhook-Adresse aus, z. B. http://192.168.1.10:8123/api/webhook/druck."))
    events = [x for x in request.form.getlist("event") if x in WEBHOOK_EVENTS]
    secret = ""
    with db() as con:
        put_setting(con, "webhook_url", url)
        put_setting(con, "webhook_events", " ".join(events))
        if not url:
            con.execute("DELETE FROM webhook_queue WHERE state = 'open'")   # nichts mehr zustellen, was einmal vorgemerkt war
        elif not secret_state(con, "WEBHOOK_SECRET")[0]:
            put_secret(con, "WEBHOOK_SECRET", secret := secrets.token_urlsafe(32))
    if not secret:
        return redirect(url_for("settings", tab="verbindungen") + "#webhook")
    r = app.make_response(settings_page("verbindungen", new_secret=secret))
    r.headers["Cache-Control"] = "no-store"
    return r


@app.post("/settings/webhook/secret")
def new_webhook_secret():
    with db() as con:
        put_secret(con, "WEBHOOK_SECRET", secret := secrets.token_urlsafe(32))
    r = app.make_response(settings_page("verbindungen", new_secret=secret))
    r.headers["Cache-Control"] = "no-store"
    return r


@app.post("/settings/webhook/test")
def test_webhook():
    """Eine Testmeldung („ping“) sofort schicken und das Ergebnis anzeigen."""
    with db() as con:
        url, secret = text_setting(con, "webhook_url"), secret_state(con, "WEBHOOK_SECRET")[0]
        if not url or not secret:
            abort(400)
        body = json.dumps({"event": "ping", "at": iso_at(now(con))})
    fail = webhook_post(url, secret, "ping", body, 0)   # außerhalb von db(): bis zu 10 s Wartezeit
    return settings_page("verbindungen", webhook_ok=not fail, webhook_err=fail), 502 if fail else 200


def public(endpoint, **kw):
    return (PUBLIC_URL or request.host_url.rstrip("/")) + url_for(endpoint, **kw)


def status_mail(con, e, to, lang):
    title = " ".join(e["title"].split())   # keine Zeilenumbrüche im Betreff
    with in_lang(lang):
        cost = estimate(con, e)
        mode, rates = order_estimate_settings(con)
        shown_cost = order_cost_estimate(con, e, cost, mode, rates)[0]
        ctx = {"e": e, "flow": flow(con, e), "windows": windows_of(con, e["id"]), "cost": cost, "shown_cost": shown_cost, "measured": bool(usage_of(con, e["id"])),
               "url": public("entry", link_id=e["id"]), "profile_url": public("profile")}
        msg = build_mail(to, f"#{e['id']:04d} {title}: {status_label(e['status'])}",
                         render_template("mail_status.txt", **ctx),
                         lambda cid: render_template("mail_status.html", cid=cid, **ctx))
    if e["status"] == "gedruckt" and e["photo"]:   # Foto vom fertigen Druck als Anhang
        ext = e["photo"].rsplit(".", 1)[1]
        with open(os.path.join(IMAGES, e["photo"]), "rb") as f:
            msg.add_attachment(f.read(), "image", "jpeg" if ext == "jpg" else ext, filename=f"druck-{e['id']}.{ext}")
    return msg


def notify(con, e):
    """Status-Meldung an den Freund auf allen Wegen, die er eingerichtet hat."""
    tell_friend(con, e, lambda: status_label(e["status"]), status=e["status"])


def friends_server(con=None):
    """ntfy-Server, auf dem Freunde ihr Thema anlegen (Einstellung der Werkstatt), mit / am Ende; leer = aus."""
    if con is None:
        with db() as c:
            return text_setting(c, "ntfy_friends")
    return text_setting(con, "ntfy_friends")


def has_way(u):
    """Erreicht den Freund eine Meldung? Per Mail (wenn der Versand eingerichtet ist), ntfy (wenn die Werkstatt einen
    Server für Freunde eingetragen hat), Apprise oder Push im Browser."""
    if (u["email"] and mail.configured()) or (u["ntfy_topic"] and friends_server()) or u["apprise_url"]:
        return True
    with db() as con:
        return bool(push_count(con, u["id"]))


def friend_row(con, e, status=None):
    """Der Freund des Auftrags, falls aktiv und nicht pausiert. Mit status (Status-Meldung) zählt zusätzlich seine Stufe;
    Nachrichten der Werkstatt kommen immer."""
    u = con.execute("SELECT email, lang, notify_level, ntfy_topic, apprise_url FROM users "
                    "WHERE id = ? AND active = 1 AND mute = 0", (e["user_id"],)).fetchone()
    if u and status and (u["notify_level"] == "messages" or (u["notify_level"] == "done" and status not in DONE)):
        return None
    return u


def tell_friend(con, e, headline, comment=None, status=None):
    """Meldung an den Freund per Mail, ntfy und Apprise, je nachdem, was er eingerichtet hat. headline() wird erst in
    seiner Sprache aufgerufen. Mit status kommt die Status-Mail, sonst eine kurze Info-Mail."""
    if not e["user_id"] or not (u := friend_row(con, e, status)):
        return
    if u["email"] and mail.configured():
        mail.send(status_mail(con, e, u["email"], u["lang"]) if status
                  else info_mail(e, u["email"], u["lang"], headline, comment, friend=True))
    msg = None
    server = friends_server(con)
    if u["ntfy_topic"] and server:
        msg = ntfy_message(e, u["lang"], headline, comment)
        own = ntfy.split(text_setting(con, "ntfy_url") or "")   # eigener Server der Werkstatt: dann gilt ihr Zugang
        ntfy.send(server + u["ntfy_topic"], secret_state(con, "NTFY_TOKEN")[0] if own and own[0] == server else None, msg)
    if u["apprise_url"]:
        msg = msg or ntfy_message(e, u["lang"], headline, comment)
        push.send(u["apprise_url"], msg["title"], msg["message"] + "\n" + msg["click"])
    push_to(con, e["user_id"], lambda: msg or ntfy_message(e, u["lang"], headline, comment))


def info_mail(e, to, lang, headline, comment=None, friend=False, url=None):
    """Kurze Mail zu einem Auftrag; headline() wird erst in der Sprache des Empfängers aufgerufen."""
    title = " ".join(e["title"].split())
    with in_lang(lang):
        ctx = {"e": e, "headline": headline(), "comment": comment,
               "url": url or public("entry", link_id=e["id"]),
               "profile_url": public("profile") if friend else None}
        return build_mail(to, f"#{e['id']:04d} {title}: {ctx['headline']}", render_template("mail_info.txt", **ctx),
                          lambda cid: render_template("mail_info.html", cid=cid, **ctx))


def notify_workshop(con, e, headline=None, comment=None, url=None):
    """Mail, ntfy- und/oder Push-Nachricht an die Werkstatt, wenn ein Freund etwas einreicht oder schreibt
    (Adresse und ntfy-Thema in Einstellungen → Werkstatt, beide getrennt pausierbar).
    url ersetzt den Auftragslink, z. B. die Warteschlange, wenn der Auftrag gerade gelöscht wird."""
    name = g.user["name"] if g.user else ""
    headline = headline or (lambda: _("Neuer Druckwunsch von {name}", name=name))
    lang = text_setting(con, "notify_lang")
    to = text_setting(con, "notify_email")
    if to and mail.configured() and not text_setting(con, "notify_mute"):
        mail.send(info_mail(e, to, lang, headline, comment, url=url))
    topic = text_setting(con, "ntfy_url")
    if topic and not text_setting(con, "ntfy_mute"):
        ntfy.send(topic, secret_state(con, "NTFY_TOKEN")[0], ntfy_message(e, lang, headline, comment, url))
    if not text_setting(con, "push_mute"):
        push_to(con, None, lambda: ntfy_message(e, lang, headline, comment, url))


def ntfy_message(e, lang, headline, comment=None, url=None):
    """Push-Nachricht zu einem Auftrag: Überschrift als Titel, darunter Auftrag und Kommentar oder Filament und Stückzahl.
    Ein Tipp auf die Nachricht öffnet den Auftrag."""
    with in_lang(lang):
        lines = [f"#{e['id']:04d} " + " ".join(e["title"].split())]
        if comment:
            lines.append(f"„{comment[:500]}“")
        else:
            if e["filament"]:
                lines.append(f"{_('Filament')}: {e['filament']} -- {color_name(e['color'])}")
            lines.append(f"{_('Stückzahl')}: {e['qty'] or 1}")
        msg = {"title": headline(), "message": "\n".join(lines),
               "click": url or public("entry", link_id=e["id"]),
               "tags": ["speech_balloon" if comment else "printer"]}
    if PUBLIC_URL:   # Symbol lädt die ntfy-App, also nur mit öffentlicher Adresse
        msg["icon"] = PUBLIC_URL + url_for("static", filename="icon-192.png")
    return msg


# --- Web Push: Meldungen direkt an den Browser eines Geräts ---------------------
# Der Absenderschlüssel (VAPID) entsteht beim ersten Bedarf und liegt verschlüsselt in der Datenbank.

def vapid_key(con, create=False):
    raw, state = secret_state(con, "VAPID_KEY")
    if raw.startswith("-----BEGIN"):   # Fork-Fassung vor 1.19.0 speicherte PEM; derselbe Schlüssel, damit die Geräte angemeldet bleiben
        raw = webpush.b64e(load_pem_private_key(raw.encode(), None).private_numbers().private_value.to_bytes(32, "big"))
        put_secret(con, "VAPID_KEY", raw)
    if not raw and create:
        if state == "broken":
            con.execute("DELETE FROM push_subs")   # Geräte hängen am alten Schlüssel (z. B. nach neuem SECRET_KEY) und müssen neu anmelden
        put_secret(con, "VAPID_KEY", raw := webpush.b64e(webpush.new_key()))
    return webpush.b64d(raw) if raw else None


def push_run(key, subject, subs, payload):
    """Im Hintergrund an alle Geräte; Abos, die der Dienst nicht mehr kennt (404/410), werden gelöscht."""
    gone = [s["endpoint"] for s in subs if webpush.send(key, subject, s, payload) in (404, 410)]
    if gone:
        with WRITE, db() as con:
            con.executemany("DELETE FROM push_subs WHERE endpoint = ?", [(x,) for x in gone])


def push_to(con, user_id, make_msg):
    """Meldung an alle Geräte eines Freundes (user_id) oder der Werkstatt (None). make_msg() baut sie erst, wenn es
    ein Gerät gibt."""
    subs = [dict(r) for r in con.execute("SELECT endpoint, p256dh, auth FROM push_subs WHERE user_id IS ?", (user_id,))]
    key = vapid_key(con) if subs else None
    if key:
        msg = make_msg()
        threading.Thread(target=push_run, args=(key, PUBLIC_URL or request.url_root.rstrip("/"), subs,
                         {"title": msg["title"], "body": msg["message"], "url": msg["click"]}), daemon=True).start()


def push_now(con, user_id, msg):
    """Testnachricht sofort an die eigenen Geräte; None oder ein kurzer Fehlertext."""
    subs = [dict(r) for r in con.execute("SELECT endpoint, p256dh, auth FROM push_subs WHERE user_id IS ?", (user_id,))]
    key = vapid_key(con)
    if not subs or not key:
        return "no device"
    subject = PUBLIC_URL or request.url_root.rstrip("/")
    codes = [webpush.send(key, subject, s, {"title": msg["title"], "body": msg["message"], "url": msg["click"]}) for s in subs]
    gone = [s["endpoint"] for s, c in zip(subs, codes) if c in (404, 410)]
    con.executemany("DELETE FROM push_subs WHERE endpoint = ?", [(x,) for x in gone])
    return None if any(c in (200, 201, 202) for c in codes) else "send failed"


def push_count(con, user_id):
    return con.execute("SELECT COUNT(*) FROM push_subs WHERE user_id IS ?", (user_id,)).fetchone()[0]


def push_owner():
    """Wem gehört ein Gerät, das sich hier anmeldet: der Werkstatt (None) oder dem angemeldeten Freund."""
    return None if g.admin else g.user["id"]


@app.get("/sw.js")
def service_worker():
    """Muss im Hauptverzeichnis liegen, damit er für die ganze App gilt."""
    return send_from_directory(app.static_folder, "sw.js", mimetype="text/javascript", max_age=0)


@app.get("/push/key")
def push_key():
    with WRITE, db() as con:   # GET sperrt sonst nicht; zwei Anfragen dürfen nicht zwei Schlüssel anlegen
        return {"key": webpush.public_key(vapid_key(con, create=True))}


@app.post("/push/subscribe")
def push_subscribe():
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    k = d.get("keys") if isinstance(d.get("keys"), dict) else {}
    endpoint, p256dh, auth = d.get("endpoint"), k.get("p256dh"), k.get("auth")
    if not all(isinstance(x, str) for x in (endpoint, p256dh, auth)) or not webpush.allowed(endpoint) \
            or not webpush.valid_keys(p256dh, auth):
        abort(400)
    with db() as con:
        con.execute("INSERT INTO push_subs (endpoint, user_id, p256dh, auth) VALUES (?, ?, ?, ?) ON CONFLICT(endpoint) "
                    "DO UPDATE SET user_id = excluded.user_id, p256dh = excluded.p256dh, auth = excluded.auth",
                    (endpoint, push_owner(), p256dh, auth))
        con.execute("DELETE FROM push_subs WHERE user_id IS ? AND rowid NOT IN "   # höchstens 10 Geräte je Konto
                    "(SELECT rowid FROM push_subs WHERE user_id IS ? ORDER BY rowid DESC LIMIT 10)", (push_owner(),) * 2)
    return {"ok": True}


@app.post("/push/unsubscribe")
def push_unsubscribe():
    d = request.get_json(silent=True)
    endpoint = d.get("endpoint") if isinstance(d, dict) else None
    with db() as con:
        if isinstance(endpoint, str):
            con.execute("DELETE FROM push_subs WHERE endpoint = ? AND user_id IS ?", (endpoint, push_owner()))
    return {"ok": True}


@app.post("/push/check")
def push_check():
    """Kennt der Server dieses Gerät für das angemeldete Konto? Das Abo selbst liegt nur im Browser."""
    d = request.get_json(silent=True)
    endpoint = d.get("endpoint") if isinstance(d, dict) else None
    with db() as con:
        known = isinstance(endpoint, str) and con.execute(
            "SELECT 1 FROM push_subs WHERE endpoint = ? AND user_id IS ?", (endpoint, push_owner())).fetchone()
    return {"on": bool(known)}


@app.post("/settings/push")
def save_webpush():
    with db() as con:
        put_setting(con, "push_mute", "1" if request.form.get("mute") else "")
        put_setting(con, "notify_lang", g.lang)
    return redirect(url_for("settings", tab="meldungen") + "#webpush")


@app.post("/settings/push/test")
def test_webpush():
    with db() as con:
        fail = push_now(con, None, {"title": _("Testnachricht von PleasePrintit"), "message": _("Klappt! So melden wir uns bei dir."),
                                    "click": public("index")})
    return settings_page("meldungen", push_ok=not fail, push_err=fail), 502 if fail else 200


@app.post("/entry/<int:link_id>/comment")
def add_comment(link_id):
    """Rückfrage oder Antwort am Auftrag; die jeweils andere Seite bekommt eine Mail."""
    text = request.form.get("text", "").strip()[:2000]
    with db() as con:
        e = get_entry(con, link_id)
        if text:
            con.execute("INSERT INTO comments (link_id, user_id, text, at) VALUES (?, ?, ?, ?)",
                        (link_id, None if g.admin else g.user["id"], text, now(con)))
            if not g.admin:
                name = g.user["name"]
                notify_workshop(con, e, lambda: _("Neuer Kommentar von {name}", name=name), text)
            else:
                tell_friend(con, e, lambda: _("Neue Nachricht von der Werkstatt"), text)
            emit(con, "order.comment", link_id, comment={"by": None if g.admin else g.user["name"], "text": text})
    return redirect(url_for("entry", link_id=link_id) + "#kommentare")


@app.post("/entry/<int:link_id>/note")
def save_note(link_id):
    with db() as con:
        get_entry(con, link_id)
        con.execute("UPDATE links SET note = ? WHERE id = ?", (request.form.get("note", "").strip()[:2000] or None, link_id))
    return redirect(url_for("entry", link_id=link_id))

@app.post("/entry/<int:link_id>/requestor_note")
def save_requestor_note(link_id):
    """Gemeinsamer Hinweis: Freund und Werkstatt dürfen ändern, der frühere Wortlaut bleibt im Verlauf (note_log)."""
    with db() as con:
        e = get_entry(con, link_id)
        text = request.form.get("requestor_note", "").strip()[:2000] or None
        if text != (e["requestor_note"] or None):
            con.execute("INSERT INTO note_log (link_id, user_id, old, new, at) VALUES (?, ?, ?, ?, ?)",
                        (link_id, None if g.admin else g.user["id"], e["requestor_note"], text, now(con)))
            con.execute("UPDATE links SET requestor_note = ? WHERE id = ?", (text, link_id))
            if g.admin:
                tell_friend(con, e, (lambda: _("Die Werkstatt hat den Hinweis geändert")) if text else (
                    lambda: _("Die Werkstatt hat den Hinweis entfernt")), text)
            else:
                name = g.user["name"]
                notify_workshop(con, e, (lambda: _("{name} hat den Hinweis geändert", name=name)) if text else (
                    lambda: _("{name} hat den Hinweis entfernt", name=name)), text)
    return redirect(url_for("entry", link_id=link_id) + "#hinweis")

@app.post("/settings/previews")
def save_previews():
    """Zugänge für Link-Vorschauen: leeres Feld = unverändert, Haken „Entfernen“ löscht. Nichts wird je wieder angezeigt."""
    with db() as con:
        for key in PREVIEW_KEYS:
            if request.form.get("clear_" + key):
                put_secret(con, key, "")
            elif value := request.form.get(key, "").strip()[:300]:
                put_secret(con, key, value)
        put_setting(con, "makerworld_api", "1" if request.form.get("makerworld_api") else "")
    return redirect(url_for("settings", tab="verbindungen") + "#vorschau")


@app.post("/settings/notify")
def save_notify():
    email = request.form.get("notify_email", "").strip()[:200]
    if email and not EMAIL_RE.match(email):
        abort(400, _("Das sieht nicht wie eine E-Mail-Adresse aus."))
    with db() as con:
        put_setting(con, "notify_email", email)
        put_setting(con, "notify_mute", "1" if request.form.get("mute") else "")
        put_setting(con, "notify_lang", g.lang)   # Mails an die Werkstatt in der Sprache, in der sie eingestellt wurde
    return redirect(url_for("settings", tab="meldungen"))


@app.post("/settings/ntfy")
def save_ntfy():
    """ntfy-Thema der Werkstatt. Zugang wie bei der Link-Vorschau: verschlüsselt, leer = unverändert, nie wieder angezeigt."""
    url = request.form.get("ntfy_url", "").strip()[:300]
    if url and not ntfy.split(url):
        abort(400, _("Das sieht nicht wie die Adresse eines ntfy-Themas aus, z. B. https://ntfy.example.org/druck."))
    friends = request.form.get("ntfy_friends", "").strip()[:300]
    split = ntfy.split(friends.rstrip("/") + "/x") if friends else None
    if friends and not split:
        abort(400, _("Das sieht nicht wie die Adresse eines ntfy-Servers aus, z. B. https://ntfy.sh."))
    with db() as con:
        put_setting(con, "ntfy_url", url)
        put_setting(con, "ntfy_friends", split[0] if split else "")
        put_setting(con, "ntfy_mute", "1" if request.form.get("mute") else "")
        put_setting(con, "notify_lang", g.lang)
        if request.form.get("clear_token"):
            put_secret(con, "NTFY_TOKEN", "")
        elif token := request.form.get("ntfy_token", "").strip()[:300]:
            put_secret(con, "NTFY_TOKEN", token)
    return redirect(url_for("settings", tab="meldungen") + "#ntfy")


@app.post("/settings/api")
def create_api_token():
    """Neuen API-Token anlegen. Der Klartext erscheint genau einmal in dieser Antwort, gespeichert wird nur der Hash."""
    name = request.form.get("name", "").strip()[:60]
    scopes = [x for x in request.form.getlist("scope") if x in API_SCOPES]
    if not name or not scopes:
        abort(400, _("Gib dem Token einen Namen und mindestens eine Berechtigung."))
    token = "ppp_" + secrets.token_urlsafe(32)
    with db() as con:
        con.execute("INSERT INTO api_tokens (name, hash, scopes, created) VALUES (?, ?, ?, ?)",
                    (name, token_hash(token), " ".join(scopes), now(con)))
    r = app.make_response(settings_page("verbindungen", new_token=token))
    r.headers["Cache-Control"] = "no-store"
    return r


@app.post("/settings/api/<int:token_id>/revoke")
def revoke_api_token(token_id):
    with db() as con:
        con.execute("UPDATE api_tokens SET active = 0 WHERE id = ?", (token_id,))
    return redirect(url_for("settings", tab="verbindungen") + "#api")


@app.post("/settings/ntfy/test")
def test_ntfy():
    """Testnachricht sofort schicken und das Ergebnis direkt anzeigen, damit sich Adresse und Zugang prüfen lassen."""
    with db() as con:
        url = text_setting(con, "ntfy_url")
        if not url:
            abort(400)
        token = secret_state(con, "NTFY_TOKEN")[0]
    fail = ntfy.send_now(url, token, {   # außerhalb von db(): bis zu 10 s Wartezeit, keine offene Verbindung
        "title": _("Testnachricht von PleasePrintit"), "tags": ["printer"],
        "message": _("Klappt! Hier meldet sich PleasePrintit bei neuen Druckwünschen und Rückfragen."),
        "click": public("index")})
    return settings_page("meldungen", ntfy_ok=not fail, ntfy_err=fail), 502 if fail else 200


def store_printer():
    """Adresse und optionalen API-Schlüssel speichern. Leerer Schlüssel bleibt, „Entfernen“ löscht ihn."""
    url = request.form.get("printer_url", "").strip()[:300]
    if url and not moonraker.base_url(url):
        abort(400, _("Das sieht nicht wie eine Drucker-Adresse aus, z. B. http://192.168.1.50:4408."))
    cam = request.form.get("camera_url", "").strip()[:300] if "camera_url" in request.form else None
    if cam and not camera.frame_url(cam):
        abort(400, _("Das sieht nicht wie eine Kamera-Adresse aus, z. B. http://192.168.1.5:1984/api/frame.jpeg?src=k2."))
    with db() as con:
        put_setting(con, "printer_url", moonraker.base_url(url) if url else "")
        if cam is not None:
            put_setting(con, "camera_url", camera.frame_url(cam) if cam else "")
        if request.form.get("clear_printer_key"):
            put_secret(con, "MOONRAKER_API_KEY", "")
        elif key := request.form.get("printer_key", "").strip()[:300]:
            put_secret(con, "MOONRAKER_API_KEY", key)
        stored = text_setting(con, "printer_url"), secret_state(con, "MOONRAKER_API_KEY")[0]
    moonraker.forget()
    return stored


def printer_fail(err):
    if err.code == "offline":
        return _("Der Drucker ist nicht erreichbar.")
    if err.code == "bad":
        return _("Moonraker antwortet nicht verständlich.")
    if err.code == "busy":
        return _("Der Drucker druckt schon ({name}).", name=err.detail or "–")
    return _("Der Drucker hat die Anfrage abgelehnt: {msg}.", msg=err.detail or _("unbekannt"))


@app.post("/settings/printer")
def save_printer():
    store_printer()
    return redirect(url_for("settings", tab="drucker") + "#drucker-k2")


@app.post("/settings/printer/test")
def test_printer():
    """Adresse speichern und sofort prüfen, ob Moonraker antwortet."""
    url, key = store_printer()
    base = moonraker.base_url(url)
    if not base:
        abort(400, _("Das sieht nicht wie eine Drucker-Adresse aus, z. B. http://192.168.1.50:4408."))
    try:
        info = moonraker.check(base, key)
    except moonraker.PrinterError as err:
        return settings_page("drucker", printer_err=printer_fail(err)), 502
    if info["klippy"] not in ("", "ready"):
        return settings_page("drucker", printer_err=_(
            "Moonraker antwortet, Klipper ist nicht bereit: {state}.", state=info["klippy"])), 502
    return settings_page("drucker", printer_ok=True, printer_version=info["version"] or "–")


@app.post("/entry/<int:link_id>/print")
def start_print(link_id):
    """Geslictes G-code an den K2 schicken: eine hinterlegte Datei (gcode_id) oder eine frisch gewählte.
    Der Auftragsstatus bleibt unverändert."""
    f = request.files.get("gcode")
    with db() as con:
        e = get_entry(con, link_id)
        if e["status"] != "geplant":
            abort(400, _("Erst annehmen, dann an den Drucker senden."))
        url, key = text_setting(con, "printer_url"), secret_state(con, "MOONRAKER_API_KEY")[0]
        gc = None
        if not (f and f.filename) and request.form.get("gcode_id"):
            gc = next((x for x in gcodes_of(con, link_id) if str(x["id"]) == request.form["gcode_id"]), None)
            if not gc:
                abort(404)
    base = moonraker.base_url(url)
    if not base:
        abort(400, _("Trag zuerst die Adresse des Druckers unter Einstellungen ein."))
    if gc:   # hinterlegter G-code: liegt schon auf der Platte, bleibt liegen
        return send_print(link_id, base, key, moonraker.gcode_name(link_id, gc["name"]),
                          os.path.join(MODELS, gc["file"]), gc["tools"], gcode_id=gc["id"])
    name = moonraker.gcode_name(link_id, f.filename if f else "")
    if not f or not name:
        abort(400, _("Nur .gcode-Dateien bis 100 MB."))
    # Die Datei bleibt auf der Platte (nicht in /tmp, das ist im Container Arbeitsspeicher) und wird nur
    # zeilenweise bzw. in Stücken gelesen: der Container hat 512 MB, ein G-code bis 100 MB (vorher bis über 400 MB belegt).
    path = os.path.join(os.path.dirname(DB), "spool-" + secrets.token_hex(8) + ".gcode")
    try:
        f.save(path)
        size = os.path.getsize(path)
        if not size or size > MAX_MODEL:
            abort(400, _("Nur .gcode-Dateien bis 100 MB."))
        with open(path, "rb") as fh:
            tools = creality.filaments(fh)
        return send_print(link_id, base, key, name, path, tools)
    finally:
        if os.path.exists(path):
            os.remove(path)


MAX_GCODES = 20   # hinterlegte G-code-Dateien je Auftrag (je bis 100 MB)


@app.post("/entry/<int:link_id>/gcode")
def save_gcode(link_id):
    """Werkstatt hinterlegt geslicte G-code-Dateien am Auftrag (eine oder mehrere, z. B. je Druckplatte).
    Gleichnamige Dateien werden ersetzt. Hochladen ohne Schreibsperre."""
    files = [f for f in request.files.getlist("gcode") if f and f.filename]
    if not files or any(not moonraker.gcode_name(link_id, f.filename) for f in files):
        abort(400, _("Nur .gcode-Dateien bis 100 MB."))
    with db() as con:
        get_entry(con, link_id)
    names = [" ".join(f.filename.replace("\\", "/").rsplit("/", 1)[-1].split())[:200] for f in files]
    os.makedirs(MODELS, exist_ok=True)
    stored = [f"gcode-{link_id}-{secrets.token_hex(8)}.gcode" for _f in files]
    tools = []
    try:
        for f, file in zip(files, stored):
            path = os.path.join(MODELS, file)
            f.save(path)
            size = os.path.getsize(path)
            if not size or size > MAX_MODEL:
                abort(400, _("Nur .gcode-Dateien bis 100 MB."))
            with open(path, "rb") as fh:
                tools.append(creality.filaments(fh))
        old = []
        with WRITE, db() as con:
            get_entry(con, link_id)
            have = {row["name"] for row in con.execute("SELECT name FROM gcodes WHERE link_id = ?", (link_id,))}
            if len(have | set(names)) > MAX_GCODES:
                abort(400, _("Höchstens {n} G-code-Dateien je Auftrag.", n=MAX_GCODES))
            for file, original, found in zip(stored, names, tools):
                prev = con.execute("SELECT file, slots FROM gcodes WHERE link_id = ? AND name = ?",
                                   (link_id, original)).fetchall()
                old += [r["file"] for r in prev]
                for r in prev:   # Spur im Container-Log, falls später eine Datei vermisst wird
                    app.logger.warning("G-code ersetzt: Auftrag %s, %s (%s → %s)", link_id, original, r["file"], file)
                con.execute("DELETE FROM gcodes WHERE link_id = ? AND name = ?", (link_id, original))
                # eine ersetzte Datei behält ihre zuletzt gesendete Fachzuordnung
                con.execute("INSERT INTO gcodes (link_id, file, name, tools, slots) VALUES (?, ?, ?, ?, ?)",
                            (link_id, file, original, json.dumps(found), prev[-1]["slots"] if prev else None))
    except BaseException:   # eine ungültige Datei: keine der neuen bleibt liegen
        for file in stored:
            drop_gcode(file)
        raise
    for name in old:
        drop_gcode(name)
    return redirect(url_for("entry", link_id=link_id, gc=1) + "#gcode")


def gcode_row(con, link_id, gcode_id):
    get_entry(con, link_id)
    row = con.execute("SELECT * FROM gcodes WHERE id = ? AND link_id = ?", (gcode_id, link_id)).fetchone()
    if not row:
        abort(404)
    return row


@app.post("/entry/<int:link_id>/gcode/<int:gcode_id>/delete")
def delete_gcode(link_id, gcode_id):
    with db() as con:
        row = gcode_row(con, link_id, gcode_id)
        old = row["file"]
        con.execute("DELETE FROM gcodes WHERE id = ?", (gcode_id,))
    # Spur im Container-Log (Gunicorn schreibt kein Zugriffsprotokoll), falls später eine Datei vermisst wird
    app.logger.warning("G-code gelöscht: Auftrag %s, %s (%s, gedruckt: %s)",
                       link_id, row["name"], old, row["printed"] or "nein")
    drop_gcode(old)
    return redirect(url_for("entry", link_id=link_id, gc=1) + "#gcode")


@app.post("/entry/<int:link_id>/gcode/<int:gcode_id>/printed")
def mark_gcode(link_id, gcode_id):
    """„Gedruckt“ je Datei von Hand setzen oder zurücknehmen."""
    with db() as con:
        gcode_row(con, link_id, gcode_id)
        con.execute("UPDATE gcodes SET printed = ? WHERE id = ?",
                    (now(con) if request.form.get("done") == "1" else "", gcode_id))
    return redirect(url_for("entry", link_id=link_id, gc=1) + "#gcode")


@app.get("/entry/<int:link_id>/gcode/<int:gcode_id>")
def download_gcode(link_id, gcode_id):
    with db() as con:
        gc = gcode_row(con, link_id, gcode_id)
    return send_from_directory(MODELS, gc["file"], mimetype="application/octet-stream",
                               as_attachment=True, download_name=download_name(gc["name"], gc["file"]))


def drop_gcode(name):
    drop_confined(MODELS, name)


def send_print(link_id, base, key, name, path, tools, gcode_id=None):
    """CFS-Fächer prüfen, die Datei unter path hochladen und mit der Fachwahl starten.
    gcode_id: hinterlegte Datei, deren Zuordnung für das nächste Mal gespeichert wird."""
    chosen = {tool["extruder"]: (request.form.get(f"slot-{tool['extruder']}") or "").strip() for tool in tools}
    if any(not slot for slot in chosen.values()):
        abort(400, _("Wähl für jede Farbe ein CFS-Fach."))
    external = [slot == "ext" for slot in chosen.values()]
    if any(external) and not all(external):
        abort(400, _("Entweder alle Farben aus dem CFS oder alle vom Spulenhalter."))
    host = urlparse(base).hostname or ""
    known = {}
    if not all(external):
        try:
            known = {slot["slot"]: slot for slot in creality.slots(host)}
        except moonraker.PrinterError:
            abort(400, _("Die CFS-Fächer sind nicht abrufbar."))
        for slot in chosen.values():
            if slot not in known:
                abort(400, _("Dieses CFS-Fach gibt es gerade nicht: {slot}.", slot=slot))
    try:
        moonraker.upload(base, key, name, path)
    except moonraker.PrinterError as err:
        if err.code == "busy":
            abort(400, _("Der Drucker druckt schon ({name}).", name=err.detail or "–"))
        if err.code == "offline":
            abort(400, _("Der Drucker ist nicht erreichbar."))
        abort(400, _("Der Drucker hat den Start abgelehnt: {msg}.", msg=err.detail or _("unbekannt")))
    try:
        creality.begin(host, moonraker.gcode_root(base, key) + "/" + name, tools, chosen, known)
    except moonraker.PrinterError as err:
        abort(400, _("Die Datei liegt auf dem Drucker, der Start mit dem Fach ist fehlgeschlagen: {msg}.",
                     msg=err.detail or _("unbekannt")))
    with db() as con:
        con.execute("UPDATE links SET print_file = ?, print_slots = ? WHERE id = ?",
                    (name, slot_text(chosen), link_id))
        if gcode_id:
            con.execute("UPDATE gcodes SET slots = ?, sent = ?, printed = NULLIF(printed, '') WHERE id = ?", (slot_text(chosen), now(con), gcode_id))
    return redirect(url_for("entry", link_id=link_id, druck="gestartet"))


def _store_once(row_id, column, filename, write):
    """write(path) legt die Datei ab (True = geklappt); die Spalte wird nur gesetzt, solange sie noch leer ist.
    Das Laden läuft ohne Schreibsperre, damit ein langsamer Drucker die App nicht aufhält."""
    assert column in ("photo", "video")
    path = os.path.join(IMAGES, filename(row_id))
    if not write(path):
        return
    with WRITE, db() as con:
        if con.execute(f"UPDATE links SET {column} = ? WHERE id = ? AND COALESCE({column}, '') = ''",
                       (os.path.basename(path), row_id)).rowcount != 1:
            os.remove(path)


def _capture_photo(url, row_id):
    data = camera.fetch(url)
    ext = image_ext(data) if data else None
    if not ext:
        return

    def write(path):
        with open(path, "wb") as out:
            out.write(data)
        return True
    _store_once(row_id, "photo", lambda i: f"{i}-foto-{secrets.token_hex(4)}.{ext}", write)


def _capture_video(printer, name, row_id):
    host = urlparse(printer).hostname
    if not host:
        return
    picked = creality.pick_video(creality.videos(host), name)
    if not picked:
        return
    _store_once(row_id, "video", lambda i: f"{i}-zeitraffer-{secrets.token_hex(4)}.mp4",
                lambda path: creality.fetch_video(host, picked.get("videoname"), path))


CAPTURE_TRIES = {}   # Job → Versuche; ponytail: nur im Speicher, nach einem Neustart beginnt die Zählung neu
CAPTURE_MAX = 40     # 40 × 15 s = 10 Minuten nach „fertig“; danach kommt kein Zeitraffer mehr


def capture_due():
    """Standbild und Zeitraffer speichern, wenn der Drucker den gesendeten Job als fertig meldet. Der Status bleibt.
    Erst die Datenbank fragen: nur Aufträge aus der App, nur was noch fehlt, und höchstens CAPTURE_MAX Versuche.
    Sonst würde der Zeitraffer (bis 100 MB) alle 15 s neu geladen, solange der Drucker „fertig“ meldet."""
    with db() as con:
        url = text_setting(con, "camera_url")
        printer = text_setting(con, "printer_url")
        key = secret_state(con, "MOONRAKER_API_KEY")[0] if printer else ""
    if not printer:
        return
    seen = moonraker.cached_status(printer, key)
    name = camera.leaf(seen.get("filename"))
    if not seen.get("ok") or seen.get("state") != "complete" or not name:
        return
    with db() as con:
        row = con.execute("SELECT id, COALESCE(photo, '') = '' AS photo, COALESCE(video, '') = '' AS video "
                          "FROM links WHERE print_file = ? ORDER BY id DESC LIMIT 1", (name,)).fetchone()
        # ponytail: beginnt der nächste Druck innerhalb von 15 s, fehlt der Haken; dann von Hand setzen
        for gc in gcodes_of(con, row["id"]) if row else []:
            if gc["sent"] and gc["printed"] is None and moonraker.gcode_name(row["id"], gc["name"]) == name:
                con.execute("UPDATE gcodes SET printed = ? WHERE id = ? AND printed IS NULL", (now(con), gc["id"]))
    if not row or not ((url and row["photo"]) or row["video"]):
        return
    CAPTURE_TRIES[name] = CAPTURE_TRIES.get(name, 0) + 1
    if CAPTURE_TRIES[name] > CAPTURE_MAX:
        return
    if url and row["photo"]:
        try:
            _capture_photo(url, row["id"])
        except Exception:
            app.logger.exception("Kamera-Standbild fehlgeschlagen")
    if row["video"]:
        try:
            _capture_video(printer, name, row["id"])
        except Exception:
            app.logger.exception("Zeitraffer fehlgeschlagen")


def run_camera():
    """Im Web-Worker: fertige Drucke fotografieren und den Zeitraffer holen. Tests rufen capture_due direkt auf."""
    while True:
        try:
            capture_due()
        except Exception:
            app.logger.exception("Kamera-Standbild fehlgeschlagen")
        time.sleep(15)


def photo_size(name):
    """(Breite, Höhe) eines Fotos, so wie der Browser es dreht (EXIF); None, wenn es nicht lesbar ist."""
    try:
        with Image.open(os.path.join(IMAGES, name)) as im:
            w, h = im.size
            # bei PNG müsste Pillow für EXIF das ganze Bild dekodieren
            turned = im.format != "PNG" and im.getexif().get(0x0112) in (5, 6, 7, 8)
            return (h, w) if turned else (w, h)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


@app.get("/entry/<int:link_id>/camera")
def order_camera(link_id):
    """Aktuelles Kamerabild, nur solange der Drucker die Datei dieses Auftrags druckt oder pausiert."""
    with db() as con:
        e = get_entry(con, link_id)
        url = text_setting(con, "camera_url")
        printer = text_setting(con, "printer_url")
        key = secret_state(con, "MOONRAKER_API_KEY")[0] if printer else ""
        wanted = e["print_file"] or ""
    seen = moonraker.cached_status(printer, key) if printer else {}
    if (not url or not wanted or not seen.get("ok") or seen.get("state") not in ("printing", "paused")
            or camera.leaf(seen.get("filename")) != wanted):
        abort(404)
    data = camera.fetch(url)
    if not data:
        abort(404)
    ext = image_ext(data) or "jpg"
    resp = app.response_class(data, mimetype="image/jpeg" if ext == "jpg" else f"image/{ext}")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/video/<name>")
def order_video(name):
    """Gespeicherter Zeitraffer. Dieselbe Berechtigung wie das Foto."""
    with db() as con:
        e = con.execute("SELECT id FROM links WHERE video = ?", (name,)).fetchone()
        if not e:
            abort(404)
        get_entry(con, e["id"])
    return send_from_directory(IMAGES, name)


@app.post("/entry/<int:link_id>/model")
def attach_model(link_id):
    """Werkstatt hinterlegt weitere 3D-Dateien zu einem Auftrag, z. B. zu einem Link."""
    files = [f for f in request.files.getlist("model") if f.filename]
    with db() as con:
        old = get_entry(con, link_id)
        if len(files) + len(parts_of(con, link_id)) > MAX_PARTS:
            abort(400, _("Höchstens {n} Dateien pro Auftrag.", n=MAX_PARTS))
        models = store_models(files) if files else None
        if not models:
            abort(400, _("Nur echte STL-, 3MF- oder STEP-Dateien bis 100 MB."))
        for m in models:
            add_part(con, link_id, m)
        sync_parts(con, link_id)
        if not old["image"]:
            add_thumbnail(con, link_id, models[0])
        # Bei mehreren Dateien erst abbuchen, wenn die Werkstatt die Auswahl gespeichert hat (Preis wird festgehalten)
        if len(parts_of(con, link_id)) == 1:
            settle(con, link_id)
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/parts")
def price_parts(link_id):
    """Häkchen: welche Dateien zählen für den Preis."""
    chosen = set(request.form.getlist("priced"))
    with db() as con:
        get_entry(con, link_id)
        for p in parts_of(con, link_id):
            con.execute("UPDATE parts SET priced = ? WHERE id = ?", (str(p["id"]) in chosen, p["id"]))
        sync_parts(con, link_id)
        settle(con, link_id)
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/parts/<int:part_id>/delete")
def delete_part(link_id, part_id):
    with db() as con:
        e = get_entry(con, link_id)
        parts = parts_of(con, link_id)
        p = next((p for p in parts if p["id"] == part_id), None)
        if not p:
            abort(404)
        if len(parts) == 1 and not e["url"]:
            abort(400, _("Die letzte Datei eines Auftrags ohne Link kann nicht gelöscht werden."))
        con.execute("DELETE FROM parts WHERE id = ?", (part_id,))
        sync_parts(con, link_id)
        drop_files([p])
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/measure")
def measure(link_id):
    """STEP kann der Server nicht vermessen: Die Auftragsseite schickt Volumen und Maße einmalig nach.
    Nur plausible Werte; sie steuern nur die Kostenschätzung, nicht die Rechte."""
    try:
        v = float(request.form.get("volume", ""))
    except ValueError:
        abort(400)
    with db() as con:
        get_entry(con, link_id)
        p = pick_part(parts_of(con, link_id))
        if not p or kind(p) != "step" or p["volume"]:
            abort(409)   # nur STEP, nur einmal
        b = bed(con)
        top = MAX_VOLUME if g.admin or not all(b) else min(MAX_VOLUME, b[0] * b[1] * b[2] / 1000)
        if not 0 < v <= top:
            abort(400)
        d = parse_dims(request.form)
        con.execute("UPDATE parts SET volume = ?, dims = ? WHERE id = ?",
                    (v, p["dims"] or (fmt_dims(d) if d else None), p["id"]))
        sync_parts(con, link_id)
        settle(con, link_id)
    return "", 204


def pick_part(parts):
    """Datei laut ?part=ID, sonst die erste; fremde oder unbekannte IDs → 404."""
    want = request.args.get("part")
    if want is None:
        return parts[0] if parts else None
    return next((p for p in parts if str(p["id"]) == want), None) or abort(404)


@app.get("/models/<int:link_id>/file")
def model_file(link_id):
    download = bool(request.args.get("download"))
    if download and not g.admin:
        abort(403)
    with db() as con:
        get_entry(con, link_id)
        p = pick_part(parts_of(con, link_id))
    if not p:
        abort(404)
    return send_from_directory(MODELS, p["file"], mimetype="application/octet-stream",
                               as_attachment=download, download_name=download_name(p["file_name"], p["file"]))


# --- „In Slicer öffnen“: Der Slicer holt die Datei selbst, ohne Anmeldung, über einen signierten Link ---

# ponytail: nur Windows/Linux-Schemata; Bambu Studio auf dem Mac braucht bambustudioopen://
SLICERS = {"orca": ("OrcaSlicer", "orcaslicer://open?file="),
           "bambu": ("Bambu Studio", "bambustudio://open?file="),
           "creality": ("Creality Print", "crealityprintlink://open?file=")}
SLICER_MAX_AGE = 3600   # Sekunden, so lange gilt ein Link ab Aufruf der Auftragsseite
slicer_signer = URLSafeTimedSerializer(app.secret_key, salt="slicer-part")   # Inhalt: ID der Datei


def chosen_slicers(con):
    return [k for k in text_setting(con, "slicers").split(",") if k in SLICERS]


def slicer_links(con, e, parts):
    """[(Name, [(Dateiname, Link), …])] für die gewählten Slicer; nur mit 3D-Datei."""
    def link(scheme, p):
        nr = f"{e['id']}" if len(parts) == 1 else f"{e['id']}-{p['id']}"
        url = public("slicer_file", token=slicer_signer.dumps(p["id"]), name=f"auftrag-{nr}.{kind(p)}")
        return scheme + quote(url, safe="")
    return [(SLICERS[k][0], [(p["file_name"], link(SLICERS[k][1], p)) for p in parts])
            for k in chosen_slicers(con)] if parts else []


@app.get("/slicer/<token>/<name>")
def slicer_file(token, name):
    """Öffentlich, aber nur mit gültigem, höchstens eine Stunde altem Link; liefert genau eine Datei."""
    try:
        part_id = slicer_signer.loads(token, max_age=SLICER_MAX_AGE)
    except BadSignature:   # auch abgelaufen
        abort(403)
    with db() as con:
        e = con.execute("SELECT file FROM parts WHERE id = ?", (part_id,)).fetchone()
    if not e or not e["file"]:
        abort(404)
    return send_from_directory(MODELS, e["file"], mimetype="application/octet-stream")


@app.post("/settings/slicers")
def save_slicers():
    with db() as con:
        put_setting(con, "slicers", ",".join(k for k in SLICERS if k in request.form.getlist("slicer")))
    return redirect(url_for("settings", tab="verbindungen"))


@app.post("/links/<int:link_id>/title")
def rename(link_id):
    """Titel nachträglich ändern (Besitzer oder Werkstatt); leer geht nicht."""
    title = request.form.get("title", "").strip()[:200]
    if not title:
        abort(400, _("Bitte einen Titel eingeben."))
    with db() as con:
        get_entry(con, link_id)   # fremde Aufträge: 404
        con.execute("UPDATE links SET title = ? WHERE id = ?", (title, link_id))
    return redirect(url_for("entry", link_id=link_id))


@app.post("/links/<int:link_id>/image")
def replace_image(link_id):
    f = request.files.get("image")
    data = f.read(MAX_IMAGE + 1) if f else b""
    ext = image_ext(data)
    if not ext or len(data) > MAX_IMAGE:
        abort(400, _("Nur JPG, PNG, GIF oder WebP bis 5 MB."))
    with db() as con:
        save_image(con, link_id, data, ext)
        # Gibt es schon ein Foto vom fertigen Druck, ersetzt die Werkstatt es gleich mit, sonst zeigt
        # der Auftrag weiter das alte. Nur aus dem Formular: das automatische Vorschaubild aus der
        # 3D-Ansicht (viewer.js) schickt das Feld nicht und überschreibt so nie ein echtes Foto.
        if g.admin and request.form.get("also_photo") and get_entry(con, link_id)["photo"]:
            store_photo(con, link_id, data, ext)
    return redirect(url_for("entry", link_id=link_id))


@app.get("/img/<name>")
def image(name):
    with db() as con:
        e = con.execute("SELECT id FROM links WHERE image = ? OR photo = ?", (name, name)).fetchone()
        if not e:
            abort(404)
        get_entry(con, e["id"])  # Rechte prüfen
    return send_from_directory(IMAGES, name)


# --- Eigenes Profil (Freunde) -------------------------------------------------

@app.route("/me", methods=["GET", "POST"])
def profile():
    if not g.user:
        return redirect(url_for("index"))
    msg = err = None
    if request.method == "POST":
        f = request.form
        # Felder, die im Formular fehlen (Mailversand oder ntfy nicht eingerichtet), bleiben unverändert
        email = f["email"].strip()[:200] if "email" in f else (g.user["email"] or "")
        topic = f["ntfy_topic"].strip()[:64] if "ntfy_topic" in f else (g.user["ntfy_topic"] or "")
        apprise = g.user["apprise_url"] or ""
        if f.get("clear_apprise"):
            apprise = ""
        elif new := f.get("apprise_url", "").strip()[:300]:
            apprise = new
        if email and not EMAIL_RE.match(email):
            err = _("Das sieht nicht wie eine E-Mail-Adresse aus.")
        elif topic and not ntfy.TOPIC_RE.fullmatch(topic):
            err = _("Ein ntfy-Thema darf nur Buchstaben, Ziffern, - und _ enthalten.")
        elif apprise != (g.user["apprise_url"] or "") and apprise and not push.valid(apprise):
            err = _("Diese Apprise-Adresse wird nicht unterstützt. Erlaubt sind Telegram, Discord, Slack, Pushover und Pushbullet, ohne „?“-Zusätze.")
        else:
            mute = 1 if f.get("mute") else 0
            level = f.get("level") if f.get("level") in NOTIFY_LEVELS else g.user["notify_level"]
            with db() as con:
                con.execute("UPDATE users SET email = ?, mute = ?, notify_level = ?, ntfy_topic = ?, apprise_url = ? WHERE id = ?",
                            (email or None, mute, level, topic or None, apprise or None, g.user["id"]))
            msg = _("Gespeichert.")
            g.user = dict(g.user, email=email or None, mute=mute, notify_level=level, ntfy_topic=topic or None, apprise_url=apprise or None)
    with db() as con:
        ctx = mine(con)
    return render_template("profile.html", msg=msg, error=err, mail_on=mail.configured(), **ctx), 400 if err else 200


def mine(con):
    """Zahlen fürs Profil: „Für dich gedruckt“ und die eigene Statistik."""
    credit = pay_mode(con) == "credit" and g.user["prepay"]
    return {"done": printed(con, g.user["id"]), "st": stats(con, g.user["id"]), "push_devices": push_count(con, g.user["id"]),
            "tip": text_setting(con, "tip_url"), "credit": credit, "balance": balance(con, g.user["id"]),
            "rows": con.execute("SELECT * FROM ledger WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                                (g.user["id"],)).fetchall() if credit else []}


@app.post("/me/push/test")
def test_push():
    """Testnachricht über ntfy und Apprise des Freundes, sofort und mit sichtbarem Ergebnis."""
    if not g.user:
        abort(403)
    with db() as con:
        server = friends_server(con)
        ctx = mine(con)
    msg = {"title": _("Testnachricht von PleasePrintit"), "message": _("Klappt! So melden wir uns bei dir."),
           "click": public("index"), "tags": ["printer"]}
    fail = None
    if g.user["ntfy_topic"] and server:   # außerhalb von db(): bis zu 10 s Wartezeit
        fail = ntfy.send_now(server + g.user["ntfy_topic"], None, msg)
    if not fail and g.user["apprise_url"]:
        fail = push.send_now(g.user["apprise_url"], msg["title"], msg["message"])
    if not fail:
        with db() as con:
            if push_count(con, g.user["id"]):
                fail = push_now(con, g.user["id"], msg)
    return render_template("profile.html", mail_on=mail.configured(), **ctx, error=fail and _("Versand fehlgeschlagen. Prüfe deine Angaben."),
                           msg=None if fail else _("Testnachricht ist raus.")), 502 if fail else 200


@app.post("/me/test")
def test_mail():
    if not (g.user and g.user["email"] and mail.configured()):
        abort(400)
    with db() as con:
        e = con.execute("SELECT * FROM links WHERE user_id = ? ORDER BY id DESC", (g.user["id"],)).fetchone()
        if not e:
            return render_template("profile.html", mail_on=True, **mine(con),
                                   error=_("Reich zuerst einen Auftrag ein – die Testmail zeigt deinen neuesten.")), 400
        fail = mail.send_now(status_mail(con, e, g.user["email"], g.lang))
        ctx = mine(con)
    return render_template("profile.html", mail_on=True, **ctx, error=fail and _("Versand fehlgeschlagen. Die Werkstatt schaut nach."),
                           msg=None if fail else _("Testmail an {to} ist raus.", to=g.user["email"])), 502 if fail else 200


@app.post("/entry/<int:link_id>/price")
def set_price(link_id):
    """Preis von Hand festlegen (0 = kostenlos); leer = wieder automatisch berechnen."""
    price = form_num("price", 0, 10_000, _("Bitte den Preis als Zahl eingeben, z. B. 12,50."))
    with db() as con:
        if get_entry(con, link_id)["paid"]:
            abort(400, _("Schon bezahlt: Der Preis lässt sich nicht mehr ändern."))
        offer = request.form.get("offer") == "1"
        if offer and price is None:
            abort(400, _("Für ein Angebot brauchst du einen Preis."))
        con.execute("UPDATE links SET price = ?, deal = ? WHERE id = ?", (price, "offer" if offer else None, link_id))
        if offer:   # Freund bekommt das Angebot per Mail, antwortet im Auftrag
            e = get_entry(con, link_id)
            tell_friend(con, e, lambda: _("Angebot der Werkstatt: {price}", price=money(price)))
        else:
            settle(con, link_id)
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/deal")
def answer_deal(link_id):
    """Preis aushandeln: Der Freund nimmt das Angebot an oder macht einen Gegenvorschlag, die Werkstatt nimmt ihn an
    (oder schickt ein neues Angebot über /price). Erst wenn beide einverstanden sind, wird gedruckt und abgebucht."""
    act = request.form.get("act")
    with db() as con:
        e = get_entry(con, link_id)
        if e["paid"] or e["status"] in PRINTED + ("abgelehnt",) or e["deal"] not in (DEAL_OPEN if g.admin else ("offer",)):
            abort(400, _("Auf diesen Preis lässt sich gerade nicht antworten. Lade die Seite neu, vielleicht hat sich schon etwas geändert."))
        if act == "accept":
            con.execute("UPDATE links SET deal = 'agreed' WHERE id = ?", (link_id,))
            settle(con, link_id)
            headline = lambda: _("Preis abgemacht: {price}", price=money(e["price"]))
        elif act == "counter" and not g.admin:
            price = form_num("price", 0, 10_000, _("Bitte den Preis als Zahl eingeben, z. B. 12,50."))
            if price is None:
                abort(400, _("Bitte den Preis als Zahl eingeben, z. B. 12,50."))
            con.execute("UPDATE links SET price = ?, deal = 'counter' WHERE id = ?", (price, link_id))
            con.execute("INSERT INTO comments (link_id, user_id, text, at) VALUES (?, ?, ?, ?)",
                        (link_id, g.user["id"], f"{_('Gegenvorschlag')}: {money(price)}", now(con)))
            headline = lambda: _("Gegenvorschlag: {price}", price=money(price))
        else:
            abort(400)
        e = get_entry(con, link_id)
        if not g.admin:
            notify_workshop(con, e, headline)
        else:
            tell_friend(con, e, headline)
    return redirect(url_for("entry", link_id=link_id))


@app.post("/entry/<int:link_id>/paid")
def set_paid(link_id):
    """Modus „order“: Die Werkstatt bestätigt, dass die Zahlung angekommen ist (oder nimmt den Haken zurück)."""
    with db() as con:
        e = get_entry(con, link_id)
        if pay_mode(con) != "order":
            abort(400)
        if request.form.get("paid") == "1":
            p = price_of(con, e)
            if p is None:
                abort(400, _("Erst einen Preis festlegen."))
            if e["deal"] in DEAL_OPEN:
                abort(400, _("Der Preis ist noch nicht abgemacht."))
            con.execute("UPDATE links SET paid = 1, price = ? WHERE id = ?", (p, link_id))
        else:
            con.execute("UPDATE links SET paid = 0 WHERE id = ?", (link_id,))
    return redirect(url_for("entry", link_id=link_id))


@app.post("/users/<int:uid>/prepay")
def toggle_prepay(uid):
    with db() as con:
        con.execute("UPDATE users SET prepay = 1 - prepay WHERE id = ?", (uid,))
        settle_all(con, uid)
    return redirect(url_for("users"))


@app.post("/users/<int:uid>/credit")
def add_credit(uid):
    """Guthaben aufladen (Betrag positiv) oder korrigieren (negativ). Das Konto kann nicht ins Minus."""
    try:
        amount = float(request.form.get("amount", "").strip().replace(",", "."))
        if not isfinite(amount):
            raise ValueError
        amount = round(amount, 2)
    except ValueError:
        abort(400, _("Bitte den Betrag als Zahl eingeben, z. B. 10 oder -5."))
    if not amount or abs(amount) > 1000:
        abort(400, _("Der Betrag muss zwischen 0,01 und 1000 liegen (mit Minus zum Abziehen)."))
    with db() as con:
        if not con.execute("SELECT 1 FROM users WHERE id = ?", (uid,)).fetchone():
            abort(404)
        if balance(con, uid) + amount < 0:
            abort(400, _("Das Guthaben kann nicht unter 0 fallen."))
        ledger(con, uid, amount, None, request.form.get("note", "").strip()[:100] or ("Aufladung" if amount > 0 else "Korrektur"))
        settle_all(con, uid)
    return redirect(url_for("users"))


@app.post("/settings/pay")
def save_pay():
    mode = request.form.get("pay_mode", "")
    if mode not in ("", "order", "credit"):
        abort(400)
    markup = form_num("pay_markup", 0, 500, _("Bitte den Aufschlag als Zahl eingeben, z. B. 20."))
    if markup is None:
        markup = MARKUP
    with db() as con:
        put_setting(con, "pay_mode", mode)
        put_setting(con, "pay_markup", str(markup))
        for (uid,) in con.execute("SELECT id FROM users WHERE prepay = 1").fetchall():
            settle_all(con, uid)
    return redirect(url_for("settings", tab="werkstatt", sub="preise"))


# --- Freunde verwalten (nur Administrator) -----------------------------------

@app.get("/stats")
def stats_page():
    with db() as con:
        return render_template("stats.html", st=stats(con))


@app.get("/users")
def users():
    with db() as con:
        people = con.execute("""
            SELECT u.*, COUNT(l.id) AS orders, COALESCE(SUM(l.size), 0) AS used
            FROM users u LEFT JOIN links l ON l.user_id = u.id GROUP BY u.id ORDER BY u.name""").fetchall()
        invites = con.execute("SELECT token, strftime('%d.%m.%Y', created, 'localtime') AS day FROM invites "
                              "WHERE used_by IS NULL AND julianday('now') - julianday(created) < ? "
                              "ORDER BY created DESC", (INVITE_DAYS,)).fetchall()
        resets = con.execute("SELECT r.token, u.name, strftime('%d.%m. %H:%M', r.created, 'localtime') AS at "
                             "FROM resets r JOIN users u ON u.id = r.user_id WHERE r.used = 0 "
                             "AND (julianday('now') - julianday(r.created)) * 24 < ? ORDER BY r.created DESC",
                             (RESET_HOURS,)).fetchall()
        done = {p["id"]: printed(con, p["id"]) for p in people}
        balances = {p["id"]: balance(con, p["id"]) for p in people}
        mode = pay_mode(con)
    return render_template("users.html", people=people, done=done, balances=balances, mode=mode, invites=invites, days=INVITE_DAYS,
                           mail_on=mail.configured(), resets=resets, reset_hours=RESET_HOURS)


@app.post("/users/invite")
def create_invite():
    with db() as con:
        con.execute("INSERT INTO invites (token) VALUES (?)", (short_token(con, "invites"),))
    return redirect(url_for("users"))


def short_token(con, table):
    """Acht Zeichen: kurz zum Abtippen; Schutz gegen Raten über die Bremse (FAILS) beim Einlösen."""
    while True:
        token = "".join(secrets.choice(INVITE_ALPHABET) for _i in range(INVITE_LEN))
        if not con.execute(f"SELECT 1 FROM {table} WHERE token = ?", (token,)).fetchone():
            return token


# --- Passwort vergessen: Link per Mail (wenn hinterlegt) oder von der Werkstatt ---------

RESET_HOURS = 24


def new_reset(con, uid):
    con.execute("UPDATE resets SET used = 1 WHERE user_id = ? AND used = 0", (uid,))
    token = short_token(con, "resets")
    con.execute("INSERT INTO resets (token, user_id) VALUES (?, ?)", (token, uid))
    return token


@app.post("/users/<int:uid>/reset")
def create_reset(uid):
    with db() as con:
        if not con.execute("SELECT 1 FROM users WHERE id = ?", (uid,)).fetchone():
            abort(404)
        new_reset(con, uid)
    return redirect(url_for("users"))


def reset_mail_on():
    """Ohne PUBLIC_URL käme die Adresse im Link aus dem Host-Header der Anfrage, den der Absender frei wählt."""
    return mail.configured() and bool(PUBLIC_URL)


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "GET":
        return render_template("forgot.html", mail_on=reset_mail_on())
    ip = request.remote_addr
    if too_many_fails(ip, "forgot"):
        return render_template("forgot.html", mail_on=reset_mail_on(),
                               error=_("Zu viele Versuche. Bitte 15 Minuten warten.")), 429
    fail(ip, "forgot")   # jede Anfrage zählt: bremst Massen-Mails und Ausspähen
    who = request.form.get("who", "").strip()[:200]
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE active = 1 AND email IS NOT NULL AND "
                        "(name = ? COLLATE NOCASE OR email = ? COLLATE NOCASE)", (who, who)).fetchone()
        if u and who and reset_mail_on():
            url = public("reset", token=new_reset(con, u["id"]))
            ctx = {"name": u["name"], "url": url, "hours": RESET_HOURS}
            with in_lang(u["lang"]):   # Mail in der Sprache des Empfängers
                msg = build_mail(u["email"], (look()[1] or "PleasePrintit") + ": " + _("Passwort zurücksetzen"),
                                 render_template("mail_reset.txt", **ctx),
                                 lambda cid: render_template("mail_reset.html", cid=cid, **ctx))
            mail.send(msg)
    # Immer dieselbe Antwort: verrät nicht, ob es Name oder Adresse gibt
    return render_template("forgot.html", mail_on=reset_mail_on(), sent=True)


@app.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    ip = request.remote_addr
    if too_many_fails(ip, "reset"):
        return slowed()
    token = token.strip().lower()
    with db() as con:
        r = con.execute("SELECT r.*, u.name FROM resets r JOIN users u ON u.id = r.user_id "
                        "WHERE r.token = ? AND r.used = 0 AND u.active = 1 "
                        "AND (julianday('now') - julianday(r.created)) * 24 < ?", (token, RESET_HOURS)).fetchone()
        if not r:
            fail(ip, "reset")
            return render_template("login.html", error=_("Dieser Link ist ungültig oder abgelaufen.")), 404
        if request.method == "GET":
            return render_template("reset.html", name=r["name"])
        pw = request.form.get("password", "")
        if len(pw) < 8:
            return render_template("reset.html", name=r["name"], error=_("Passwort: mindestens 8 Zeichen.")), 400
        con.execute("UPDATE users SET pw = ?, oidc = NULL, session_version = session_version + 1 WHERE id = ?", (generate_password_hash(pw), r["user_id"]))   # auch SSO-Verknüpfung lösen
        con.execute("UPDATE resets SET used = 1 WHERE user_id = ?", (r["user_id"],))   # alle offenen Links ungültig
    sign_in(r["user_id"])
    return redirect(url_for("index"))


@app.post("/users/<int:uid>/toggle")
def toggle_user(uid):
    with db() as con:
        con.execute("UPDATE users SET active = 1 - active WHERE id = ?", (uid,))
    return redirect(url_for("users"))


# --- Werkstatt-Einstellungen: Druckbereich, Filamente, Farben (nur Administrator) ---

@app.get("/settings")
def settings():
    tab = request.args.get("tab")
    return settings_page(tab if tab in ("drucker", "filamente", "werkstatt", "meldungen", "verbindungen", "rechtliches") else "drucker")


WORKSHOP_TABS = ("allgemein", "hilfe", "preise", "sicherung")   # zweite Reiterreihe unter „Werkstatt“


def settings_page(tab, **extra):
    sub = extra.pop("sub", None) or request.args.get("sub")
    extra["sub"] = sub if sub in WORKSHOP_TABS else WORKSHOP_TABS[0]
    with db() as con:
        options = filament_options(con)
        have = {f["name"].lower() for f, _c in options}
        return render_template("settings.html", tab=tab, bed=bed(con), options=options, random=RANDOM,
                               types=[t for t in FILAMENT_TYPES if t.lower() not in have],
                               fill=setting(con, "fill", FILL), imp=impressum_data(con), imp_fields=IMPRESSUM,
                               archive_days=int(setting(con, "archive_days", ARCHIVE_DAYS)),
                               max_open=int(setting(con, "max_open", MAX_OPEN)) or MAX_OPEN,
                               tip=text_setting(con, "tip_url"), notify_email=text_setting(con, "notify_email"),
                               notify_mute=text_setting(con, "notify_mute"), pay_mode=pay_mode(con),
                               pay_markup=setting(con, "pay_markup", MARKUP), estimate_mode=cost_estimate_mode(con),
                               price_calculation=price_calculation_mode(con),
                               advanced_prices=advanced_price_settings(con) if tab == "werkstatt" else {},
                               advanced_limits={key: spec[1] for key, spec in ADVANCED_PRICING.items()},
                               mail_on=mail.configured(), prev_state={k: secret_state(con, k)[1] for k in PREVIEW_KEYS}, slicers=SLICERS, chosen=chosen_slicers(con),
                               datenschutz=text_setting(con, "datenschutz"),
                               hello=text_setting(con, "hello_text"), house_rules=text_setting(con, "house_rules"),
                               help_text=text_setting(con, "help_text") or i18n.help_template(g.lang),
                               printer_text=text_setting(con, "printer_text"), printer_specs=text_setting(con, "printer_specs"),
                               ntfy_url=text_setting(con, "ntfy_url"), ntfy_friends=text_setting(con, "ntfy_friends"), ntfy_mute=text_setting(con, "ntfy_mute"),
                               ntfy_token=secret_state(con, "NTFY_TOKEN")[1],
                               push_mute=text_setting(con, "push_mute"), push_devices=push_count(con, None),
                               printer_url=text_setting(con, "printer_url"), makerworld_api=text_setting(con, "makerworld_api"),
                               camera_url=text_setting(con, "camera_url"),
                               printer_key=secret_state(con, "MOONRAKER_API_KEY")[1],
                               bambuddy_url=text_setting(con, "bambuddy_url"),
                               spoolman_url=text_setting(con, "spoolman_url"),
                               empty_colors={f"c:{r[0]}" for r in con.execute("SELECT id FROM colors WHERE empty")},
                               bambuddy_key=secret_state(con, "BAMBUDDY_KEY")[1],
                               filament_price=filament_price, max_filament_price=MAX_FILAMENT_PRICE,
                               bb_minutes=int(setting(con, "bambuddy_sync_minutes")),
                               bb_price_rule=text_setting(con, "bambuddy_price_rule") or "highest",
                               bb_sync_state=text_setting(con, "bambuddy_sync_state"),
                               sm_minutes=int(setting(con, "spoolman_sync_minutes")),
                               sm_price=text_setting(con, "spoolman_price") or "max",
                               sm_price_down=text_setting(con, "spoolman_price_down"),
                               sm_synced=bool(text_setting(con, "spoolman_synced")),
                               sm_sync_state=text_setting(con, "spoolman_sync_state"),
                               api_tokens=con.execute("SELECT * FROM api_tokens WHERE active = 1 ORDER BY id").fetchall() if tab == "verbindungen" else [],
                               api_scopes=API_SCOPES,
                               webhook_url=text_setting(con, "webhook_url"), webhook_events=text_setting(con, "webhook_events").split(),
                               webhook_has_secret=bool(secret_state(con, "WEBHOOK_SECRET")[0]), webhook_all=WEBHOOK_EVENTS,
                               webhook_log=con.execute("SELECT * FROM webhook_queue ORDER BY id DESC LIMIT 8").fetchall() if tab == "verbindungen" else [],
                               privacy_extra=privacy_extra(con, g.lang),
                               template=i18n.PRIVACY_TEMPLATES.get(g.lang, DATENSCHUTZ_TEMPLATE), **extra)


# --- Systemsicherung herunterladen und wiederherstellen ----------------------
# Datenbank und Bilder. Die 3D-Dateien bleiben außen vor (können sehr groß sein, siehe compose.models.yaml).

MAX_RESTORE_UNPACKED = 2 * 1024**3
RESTORE_NAME = re.compile(r"^(images|models)/[A-Za-z0-9_-][A-Za-z0-9_.-]*$")


def confirm_admin_password():
    """Die Sicherung enthält alle Konten: Eine offene Sitzung allein genügt nicht."""
    if too_many_fails(None, "confirm"):   # nur mit Admin-Sitzung erreichbar: ein gemeinsamer Zähler genügt
        abort(429)
    if not hmac.compare_digest(request.form.get("password", "").encode(), ADMIN_PASSWORD.encode()):
        fail(None, "confirm")
        abort(403, _("Das Passwort stimmt nicht."))


@app.post("/settings/backup/download")
def download_backup():
    confirm_admin_password()
    f = tempfile.TemporaryFile(dir=os.path.dirname(DB))   # verschwindet beim Schließen von selbst
    backup.write_archive(f, os.path.dirname(DB), ("images",))
    f.seek(0)
    return send_file(f, mimetype="application/gzip", as_attachment=True,
                     download_name=f"pleaseprintit-system-{date.today():%Y-%m-%d}.tar.gz")


def unpack_backup(upload, target):
    """Nur app.db, images/<name> und models/<name> als normale Dateien; alles andere → ValueError."""
    total, names = 0, []
    with tarfile.open(fileobj=upload, mode="r:gz") as tar:
        for m in tar:
            if m.isdir() and m.name in ("images", "models"):
                continue
            total += m.size
            if not m.isfile() or m.name in names or total > MAX_RESTORE_UNPACKED or not (m.name == "app.db" or RESTORE_NAME.match(m.name)):
                raise ValueError(f"unexpected entry {m.name[:80]}")
            tar.extract(m, target, filter="data")
            names.append(m.name)
    if "app.db" not in names:
        raise ValueError("app.db missing")
    con = sqlite3.connect(os.path.join(target, "app.db"))
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if not {"links", "users", "settings"} <= tables or con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("not a PleasePrintit database")
    finally:
        con.close()
    return [n for n in names if n != "app.db"]


@app.post("/settings/backup/restore")
def restore_backup():
    confirm_admin_password()
    upload = request.files.get("backup")
    if not upload:
        abort(400)
    data = os.path.dirname(DB)
    with tempfile.TemporaryDirectory(dir=data) as tmp:
        try:
            files = unpack_backup(upload.stream, tmp)
        except (tarfile.TarError, sqlite3.DatabaseError, ValueError, EOFError, OSError, zlib.error) as e:
            app.logger.warning("Wiederherstellung abgelehnt: %s", e)
            abort(400, _("Das ist keine gültige PleasePrintit-Sicherung. Es wurde nichts geändert."))
        with open(os.path.join(data, f"vor-wiederherstellung-{datetime.now():%Y-%m-%d_%H%M%S}.tar.gz"), "wb") as f:
            backup.write_archive(f, data, ("images",))
        for name in files:
            folder, base = name.split("/")
            target = IMAGES if folder == "images" else MODELS   # MODELS kann ein eigener Mount sein
            shutil.move(os.path.join(tmp, folder, base), os.path.join(target, base))
        backup.copy_db(os.path.join(tmp, "app.db"), DB)
    with db() as con:   # db() ergänzt dabei fehlende Spalten einer älteren Sicherung
        put_setting(con, "session_epoch", secrets.token_hex(8))
    return settings_page("werkstatt", sub="sicherung", restored=True)


# --- Impressum und Datenschutz (öffentlich; die Werkstatt pflegt beides in den Einstellungen) ---

IMPRESSUM = (("imp_name", "Name", True), ("imp_street", "Straße und Hausnummer", True),
             ("imp_city", "PLZ und Ort", True), ("imp_email", "E-Mail", True), ("imp_phone", "Telefon", False))
DATENSCHUTZ_TEMPLATE = i18n.PRIVACY_TEMPLATES["de"] = """Verantwortlich
Die Person aus dem Impressum.

Was gespeichert wird
– Konto: Name, Passwort (nur als verschlüsselter Hash), optional E-Mail-Adresse, Sprache
– Aufträge: Links, hochgeladene 3D-Dateien, Vorschaubilder, gewähltes Filament
– Ein Anmelde-Cookie (30 Tage) und ein Sprach-Cookie, beide technisch notwendig; keine Tracking- oder Werbe-Cookies
– Der Server protokolliert kurzzeitig IP-Adressen zum Schutz vor Angriffen

Wozu
Nur um Druckwünsche anzunehmen, abzuarbeiten und – falls gewünscht – per E-Mail über den Status zu informieren. Keine Weitergabe an Dritte, keine Analyse-Dienste, keine externen Schriften oder Skripte.

Wo
Auf einem privaten Server in Deutschland. Status-Mails werden über den E-Mail-Anbieter der Werkstatt verschickt.

Deine Rechte
Auskunft, Berichtigung und Löschung deiner Daten: kurze Nachricht an die Werkstatt genügt. Die E-Mail-Adresse kannst du jederzeit selbst im Profil löschen."""


def impressum_data(con):
    return {k: text_setting(con, k) for k, *_rest in IMPRESSUM}


def scramble(data):
    """Impressum-Daten nicht lesbar ins HTML: JSON → Base64 → umgedreht. static/legal.js setzt es im Browser
    zusammen. ponytail: hält Adress-Sammler ohne JavaScript ab, keine echte Verschlüsselung."""
    return base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()[::-1]


def privacy_extra(con, lang):
    """Absätze zu ntfy, Apprise und Push, die die Datenschutzseite selbst anhängt, sobald der Weg genutzt wird."""
    texts = i18n.PRIVACY_EXTRA.get(lang, i18n.PRIVACY_EXTRA["de"])
    parts = []
    if server := friends_server(con):
        parts.append(texts["ntfy"].format(server=server))
    if text_setting(con, "ntfy_url"):
        parts.append(texts["ntfy_own"])
    if con.execute("SELECT 1 FROM users WHERE active = 1 AND apprise_url IS NOT NULL AND apprise_url != '' LIMIT 1").fetchone():
        parts.append(texts["apprise"])
    if con.execute("SELECT 1 FROM push_subs WHERE user_id IS NOT NULL LIMIT 1").fetchone():
        parts.append(texts["push"])
    return "\n\n".join(parts)


@app.get("/<any(impressum, datenschutz):page>")
def legal(page):
    if DEMO and (base := os.environ.get("DEMO_LEGAL_URL", "").rstrip("/")):   # Demo: Impressum und Datenschutz der Webseite
        return redirect(f"{base}/{page}.php")
    with db() as con:
        if page == "impressum":
            data = impressum_data(con)
            ctx = {"blob": scramble(data) if data["imp_name"] else ""}
        else:
            text = text_setting(con, "datenschutz")
            ctx = {"text": f"{text}\n\n{privacy_extra(con, g.lang)}".strip() if text else ""}
    return render_template("legal.html", title=_(page.capitalize()), page=page, **ctx)


# --- „So funktioniert's“ (öffentlich, damit auch Eingeladene ohne Konto es lesen können) ---

# [Text](https://…) oder eine nackte Adresse; nur http/https, Klammern in der Adresse nur paarweise
_URL = r"https?://(?:[^\s()<>\[\]\"]|\([^\s()<>]*\))+"
LINK_RE = re.compile(rf"\[([^\]\n]+)\]\(({_URL})\)|({_URL})")


@app.template_filter("links")
def links(text):
    """Werkstatt-Texte mit anklickbaren Links. Alles andere bleibt Text: Markup() % maskiert jeden Wert."""
    out, pos = [], 0
    for m in LINK_RE.finditer(text):
        label, url, bare = m.groups()
        end = m.end()
        if bare:
            url = label = bare.rstrip(".,;:!?'")   # Satzzeichen gehören nicht zur Adresse
            end = m.start() + len(url)
        out.append(escape(text[pos:m.start()]))
        out.append(Markup('<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>') % (url, label))
        pos = end
    out.append(escape(text[pos:]))
    return Markup("").join(out)


def text_blocks(text):
    """Leerzeile = neuer Abschnitt, erste Zeile = Überschrift. Ein einzeiliger Abschnitt ist nur Text."""
    blocks = []
    for part in re.split(r"\n\s*\n", text.strip()):
        head, _sep, body = part.partition("\n")
        if part:
            blocks.append((head, body) if body else ("", head))
    return blocks


def spec_rows(text):
    """Eine Zeile „Name: Wert“ je Tabellenzeile; ohne Doppelpunkt ist die Zeile eine Zwischenüberschrift."""
    rows = []
    for line in text.splitlines():
        if line := line.strip():
            name, *value = re.split(r":(?!//)", line, maxsplit=1)   # das „://“ einer Adresse trennt nicht
            rows.append((name.strip(), value[0].strip() if value else None))
    return rows


@app.get("/hilfe")
def help_page():
    with db() as con:
        own, rules = text_setting(con, "help_text"), text_setting(con, "house_rules")
        printer, size = text_setting(con, "printer_text"), bed(con)
        specs = spec_rows(text_setting(con, "printer_specs"))
        # öffentliche Seite: nur vorrätige Farben, auch wenn die Werkstatt selbst schaut
        stock = [(f["name"], [c for c in colors[1:]]) for f, colors in filament_options(con, empty=False)]
    stock = [(name, colors) for name, colors in stock if colors]
    tabs = [("faq", _("FAQ"))]
    if rules:
        tabs.append(("regeln", _("Hausregeln")))
    if printer or specs or stock or any(size):
        tabs.append(("drucker", _("Der Drucker")))
    tab = request.args.get("tab")
    return render_template("help.html", tabs=tabs, tab=tab if tab in dict(tabs) else "faq",
                           tips=text_blocks(own or i18n.help_template(g.lang)), rules=text_blocks(rules),
                           printer=text_blocks(printer), specs=specs, stock=stock, bed=size)


@app.post("/settings/help")
def save_help():
    def field(key, limit):
        return request.form.get(key, "").replace("\r\n", "\n").strip()[:limit]

    tips = field("help_text", 6000)
    with db() as con:
        put_setting(con, "hello_text", field("hello_text", 600))
        # unveränderter Standardtext wird nicht gespeichert: er bleibt so in jeder Sprache übersetzt
        put_setting(con, "help_text", "" if tips in {t.strip() for t in i18n.HELP_TEMPLATES.values()} else tips)
        put_setting(con, "house_rules", field("house_rules", 6000))
        put_setting(con, "printer_text", field("printer_text", 6000))
        put_setting(con, "printer_specs", field("printer_specs", 3000))
    return redirect(url_for("settings", tab="werkstatt", sub="hilfe") + "#hilfe-texte")


@app.get("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /\n", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.post("/settings/legal")
def save_legal():
    f = request.form
    with db() as con:
        values = {k: f.get(k, "").strip()[:200] for k, *_rest in IMPRESSUM}
        if values["imp_email"] and not EMAIL_RE.match(values["imp_email"]):
            abort(400, _("Die E-Mail-Adresse im Impressum sieht nicht richtig aus."))
        ds = f.get("datenschutz", "").strip()[:10000]
        templates = {t.strip() for t in i18n.PRIVACY_TEMPLATES.values()}
        values["datenschutz"] = "" if ds in templates else ds   # unveränderte Vorlage nicht veröffentlichen
        for k, v in values.items():
            put_setting(con, k, v)
    return redirect(url_for("settings", tab="rechtliches"))


def parse_url(url):
    """Adresse lesen; fehlerhafte IPv6-Adressen sind ungültig."""
    try:
        return urlparse(url)
    except ValueError:
        return None


def valid_http_url(url):
    p = parse_url(url)
    return bool(p and p.scheme in ("http", "https") and p.hostname)


def valid_tip(url):
    """Trinkgeld-Link: nur https mit echtem Rechnernamen, sonst None. Leer = kein Knopf."""
    p = parse_url(url)
    return url if p and p.scheme == "https" and p.hostname and "." in p.hostname and not p.username else None


@app.post("/settings/tip")
def save_tip():
    """Link für den Trinkgeld-Knopf, z. B. PayPal.me oder Ko-fi. Die App selbst verarbeitet kein Geld."""
    url = request.form.get("tip_url", "").strip()[:300]
    if url and not valid_tip(url):
        abort(400, _("Bitte eine vollständige Adresse mit https:// eintragen, z. B. https://paypal.me/deinname."))
    with db() as con:
        put_setting(con, "tip_url", url)
    return redirect(url_for("settings", tab="werkstatt", sub="preise"))


@app.post("/settings/bed")
def save_bed():
    with db() as con:
        for k in ("bed_x", "bed_y", "bed_z", "fill", "archive_days", "max_open"):
            if k not in request.form:
                continue
            v = form_num(k, 0, {"fill": 100, "archive_days": 3650, "max_open": 1000}.get(k, 10_000), digits=3)
            put_setting(con, k, "" if v is None else str(v))
    return redirect(url_for("settings", tab="werkstatt" if "archive_days" in request.form or "max_open" in request.form else "drucker"))


@app.post("/settings/currency")
def save_currency():
    c = request.form.get("currency")
    if c not in CURRENCIES:
        abort(400)
    with db() as con:
        previous = workshop_currency(con)
        if c != previous:
            # Ältere Importe wurden in der bisherigen Werkstatt-Währung angezeigt.
            con.execute("UPDATE filaments SET bambuddy_price_currency = ? "
                        "WHERE bambuddy_price = 1 AND bambuddy_price_currency IS NULL", (previous,))
            put_setting(con, "bambuddy_last_attempt", 0)
        put_setting(con, "currency", c)
    return redirect(url_for("settings", tab="werkstatt", sub="preise"))


@app.post("/settings/cost-estimate")
def save_cost_estimate():
    mode = request.form.get("cost_estimate")
    calculation = request.form.get("price_calculation")
    if mode not in ("materials", "full") or calculation not in (None, "simple", "advanced"):
        abort(400)
    with db() as con:
        put_setting(con, "cost_estimate", mode)
        if calculation is not None:
            put_setting(con, "price_calculation", calculation)
        for key, (default, maximum) in ADVANCED_PRICING.items():
            if key not in request.form:
                continue
            value = form_num(key, 0, maximum, digits=4)
            if value is not None and not Decimal(str(value)).is_finite():
                abort(400, _("Bitte eine Zahl eingeben."))
            put_setting(con, key, default if value is None else value)
    return redirect(url_for("settings", tab="werkstatt", sub="preise") + "#cost-estimate")


@app.post("/settings/look")
def save_look():
    d = request.form.get("design")
    if d not in DESIGNS:
        abort(400)
    with db() as con:
        put_setting(con, "design", d)
        put_setting(con, "shop_name", " ".join(request.form.get("shop_name", "").split())[:SHOP_NAME_MAX])
    return redirect(url_for("settings", tab="werkstatt", sub="allgemein"))


# --- Bambuddy (optional): Filamente, Farben und Kilopreise übernehmen --------

BAMBUDDY_SYNC = threading.Lock()

@app.post("/settings/bambuddy")
def save_bambuddy():
    url = request.form.get("bambuddy_url", "").strip().rstrip("/")[:300]
    if url and not valid_http_url(url):
        abort(400, _("Bitte einen Link mit http:// oder https:// eingeben."))
    with db() as con:
        clear = request.form.get("clear_key")
        key = request.form.get("bambuddy_key", "").strip()[:300]
        if url != text_setting(con, "bambuddy_url") or clear or key:
            put_setting(con, "bambuddy_last_attempt", 0)
            put_setting(con, "bambuddy_sync_state", "")
        put_setting(con, "bambuddy_url", url)
        if clear or key:
            put_secret(con, "BAMBUDDY_KEY", "" if clear else key)
    return redirect(url_for("settings", tab="verbindungen") + "#bambuddy")


@app.post("/settings/bambuddy/sync-settings")
def save_bambuddy_sync():
    rule = request.form.get("price_rule")
    minutes = request.form.get("minutes", "")
    if rule not in ("highest", "median") or not re.fullmatch(r"[0-9]{1,5}", minutes) or int(minutes) > 10080:
        abort(400)
    with db() as con:
        put_setting(con, "bambuddy_sync_minutes", int(minutes))
        put_setting(con, "bambuddy_price_rule", rule)
    return redirect(url_for("settings", tab="filamente") + "#bambuddy-sync")


def read_json(req, limit):
    try:
        with ntfy._open(req, timeout=10) as r:
            body = r.read(limit + 1)
    except http.client.HTTPException as e:
        raise OSError(str(e)) from e
    if len(body) > limit:
        raise ValueError("JSON response exceeds the size limit")
    return json.loads(body)


def fetch_bambuddy(url, key, path, limit):
    # Die Werkstatt legt die Adresse fest, oft im Heimnetz. Keine Weiterleitungen mit dem API-Schlüssel.
    req = urllib.request.Request(url + path, headers={"X-API-Key": key, "User-Agent": "PleasePrintit"})
    return read_json(req, limit)


def fetch_spools(url, key):
    data = fetch_bambuddy(url, key, "/api/v1/inventory/spools", 5_000_000)
    if not isinstance(data, list) or any(
            not isinstance(sp, dict) or not isinstance(sp.get("material"), str) or not sp["material"].strip() or
            any(sp.get(key) is not None and not isinstance(sp[key], str)
                for key in ("subtype", "color_name", "rgba", "archived_at"))
            for sp in data):
        raise ValueError("unexpected spool list")
    return data


def fetch_bambuddy_settings(url, key):
    data = fetch_bambuddy(url, key, "/api/v1/settings/", 1_000_000)
    currency = data.get("currency") if isinstance(data, dict) else None
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
        raise ValueError("Bambuddy did not return a currency code")
    threshold = data.get("low_stock_threshold", 20)
    if type(threshold) not in (int, float) or not 0 < threshold < 100:
        raise ValueError("Bambuddy returned an invalid low stock threshold")
    return currency.upper(), threshold


@functools.lru_cache(maxsize=24)
def fetch_exchange_rate(source, target, _hour):
    # Die stündliche Cache-Grenze spart Abrufe der täglichen Referenzkurse.
    req = urllib.request.Request(f"https://api.frankfurter.dev/v2/rate/{source}/{target}")
    try:
        data = read_json(req, 4096)
    except (OSError, ValueError) as e:
        raise ValueError(f"Frankfurter: {e}") from e
    if not isinstance(data, dict) or data.get("base") != source or data.get("quote") != target:
        raise ValueError("Frankfurter returned an unexpected currency pair")
    rate = data.get("rate")
    if type(rate) not in (int, float) or not 0 < rate < 10**12:
        raise ValueError("Frankfurter returned an invalid exchange rate")
    return rate


def spool_type(material, subtype):
    """Material und Untersorte von Bambuddy → Sorte aus FILAMENT_TYPES, sonst None."""
    known = {t.lower(): t for t in FILAMENT_TYPES} | {"pa": "PA (Nylon)", "nylon": "PA (Nylon)"}
    m = str(material or "").strip().lower()
    s = str(subtype or "").strip().lower().replace("matte", "matt")
    return known.get(f"{m} {s}") or known.get(f"{m}-{s}") or known.get(m)


def spool_stock(spool, threshold):
    weight, used = spool.get("label_weight"), spool.get("weight_used")
    if (type(weight) not in (int, float) or not 0 <= weight < float("inf") or
            type(used) not in (int, float) or not 0 <= used < float("inf")):
        return "unknown"  # Fehlende Gewichte reichen nicht, um eine Farbe auszublenden.
    remaining = weight - used
    if remaining <= 0:
        return "missing"
    override = spool.get("low_stock_threshold_pct")
    if type(override) in (int, float) and 0 < override < 100:
        threshold = override
    if threshold is None:
        return "unknown"
    return "low" if (remaining / weight) * 100 < threshold else "available"


def match_spool_colors(con, colors, excluded):
    """Keine IDs freigeben: Alte Formulare dürfen nie auf eine andere Farbe zeigen."""
    added, removed = 0, 0
    local = con.execute(
        "SELECT c.id, c.name, c.bambuddy_owned, c.bambuddy_stock, c.spoolman_has_stock, f.name AS filament "
        "FROM colors c JOIN filaments f ON f.id = c.filament_id").fetchall()
    existing = {(row["filament"], row["name"].casefold()) for row in local}
    manual = {(row["filament"], row["name"].casefold()) for row in local if not row["bambuddy_owned"]}
    for row in local:
        key = (row["filament"], row["name"].casefold())
        match = colors.get(key)
        status = match[2] if match else None
        if status == "unknown":
            status = "low" if row["bambuddy_stock"] == "low" else "available"
        if row["bambuddy_owned"]:
            material = row["filament"].casefold()
            if key in manual or (material, key[1]) in excluded or (material, "") in excluded:
                status = "shadowed"
            elif status is None:
                status = "missing"
        if status != row["bambuddy_stock"]:
            con.execute("UPDATE colors SET bambuddy_stock = ? WHERE id = ?", (status, row["id"]))
            removed += status == "missing" and not row["spoolman_has_stock"]
    for key, (name, rgb, status) in colors.items():
        if key in existing or not rgb:
            continue
        kind_, _ = key
        con.execute("INSERT OR IGNORE INTO filaments (name, density) VALUES (?, ?)", (kind_, FILAMENT_TYPES[kind_]))
        fid = con.execute("SELECT id FROM filaments WHERE name = ?", (kind_,)).fetchone()[0]
        con.execute("INSERT INTO colors (filament_id, name, hex, bambuddy_owned, bambuddy_stock) VALUES (?, ?, ?, 1, ?)",
                    (fid, name, rgb, "available" if status == "unknown" else status))
        added += 1
    return added, removed


def add_spools(con, spools, currency, exchange_rate, threshold):
    """Farben und Kilopreise anhand des vollständigen Bambuddy-Bestands abgleichen."""
    updated, skipped = 0, set()
    colors, prices = {}, {}
    excluded = {tuple(row) for row in con.execute("SELECT filament, color FROM bambuddy_exclusions")}
    for sp in spools:
        if not isinstance(sp, dict) or sp.get("archived_at"):
            continue
        kind_ = spool_type(sp.get("material"), sp.get("subtype"))
        if kind_ and (kind_.casefold(), "") in excluded:
            continue
        price = sp.get("cost_per_kg")
        if currency and kind_ and type(price) in (int, float) and 0 < price <= MAX_FILAMENT_PRICE:
            prices.setdefault(kind_, []).append(Decimal(str(price)))
        rgb = "#" + str(sp.get("rgba") or "").lstrip("#")[:6].lower()
        rgb = rgb if HEX_RE.match(rgb) else None
        name = str(sp.get("color_name") or "").strip()[:40] or rgb
        if not kind_ or not rgb or name.casefold() == RANDOM.casefold():
            skipped.add(" ".join(str(sp[k]) for k in ("material", "subtype", "color_name") if sp.get(k))[:80] or "?")
        if not kind_ or not name or name.casefold() == RANDOM.casefold():
            continue
        if (kind_.casefold(), name.casefold()) in excluded:
            continue
        status = spool_stock(sp, threshold)
        if status == "missing":
            continue
        key = (kind_, name.casefold())
        previous = colors.get(key)
        if previous:
            old_name, old_rgb, old_status = previous
            if old_status == "available":
                status = "available"
            elif old_status == "unknown" and status == "low":
                status = "unknown"
            colors[key] = (old_name, old_rgb or rgb, status)
        else:
            colors[key] = (name, rgb, status)
    added, removed = match_spool_colors(con, colors, excluded)
    aggregate = median if text_setting(con, "bambuddy_price_rule") == "median" else max
    multiplier = Decimal(str(exchange_rate)) if exchange_rate is not None else Decimal(1)
    for kind_, rates in prices.items():
        price = float(round(aggregate(rates) * multiplier, 2))
        if not 0 < price <= MAX_FILAMENT_PRICE:
            if exchange_rate is not None:
                raise ValueError(f"Converted price for {kind_} is outside the supported range ({currency}/kg)")
            continue
        con.execute("INSERT OR IGNORE INTO filaments (name, density) VALUES (?, ?)", (kind_, FILAMENT_TYPES[kind_]))
        updated += con.execute(
            "UPDATE filaments SET price_kg = ?, bambuddy_price = 1, bambuddy_price_currency = ? "
            "WHERE name = ? AND (price_kg IS NULL OR bambuddy_price = 1) "
            "AND (price_kg IS NOT ? OR bambuddy_price_currency IS NOT ?)",
            (price, currency, kind_, price, currency)).rowcount
    return added, updated, removed, sorted(skipped)


def bambuddy_connection(con):
    return (text_setting(con, "bambuddy_url"), secret_state(con, "BAMBUDDY_KEY")[0],
            workshop_currency(con), text_setting(con, "session_epoch"))


def sync_bambuddy(scheduled=False):
    if not BAMBUDDY_SYNC.acquire(blocking=False):
        return None
    try:
        with WRITE, db() as con:
            url = text_setting(con, "bambuddy_url")
            minutes = setting(con, "bambuddy_sync_minutes")
            attempted = time.time()
            if not url:
                return None
            if scheduled and (not minutes or attempted < setting(con, "bambuddy_last_attempt") + minutes * 60):
                return None
            connection = bambuddy_connection(con)
            url, key, currency, _epoch = connection
            put_setting(con, "bambuddy_last_attempt", attempted)
        try:
            spools = fetch_spools(url, key)
            rate = None
            try:
                source, threshold = fetch_bambuddy_settings(url, key)
            except (OSError, ValueError) as e:
                app.logger.warning("Bambuddy-Einstellungen nicht verfügbar: %s", e)
                source, threshold = None, None
            if source and source != currency:
                rate = fetch_exchange_rate(source, currency, int(attempted // 3600))
            with WRITE, db() as con:
                if bambuddy_connection(con) != connection or (scheduled and not setting(con, "bambuddy_sync_minutes")):
                    return None
                result = add_spools(con, spools, currency if source else None, rate, threshold)
                put_setting(con, "bambuddy_sync_state", "ok" if source else "partial")
                return result
        except (OSError, ValueError):
            with WRITE, db() as con:
                if bambuddy_connection(con) == connection:
                    put_setting(con, "bambuddy_sync_state", "failed")
            raise
    finally:
        BAMBUDDY_SYNC.release()


def run_bambuddy_sync():
    while True:
        try:
            sync_bambuddy(scheduled=True)
        except Exception:
            app.logger.exception("Automatischer Bambuddy-Abruf fehlgeschlagen")
        time.sleep(5)


@app.post("/settings/bambuddy/import")
def import_bambuddy():
    with db() as con:
        if not text_setting(con, "bambuddy_url"):
            abort(400)
    try:
        result = sync_bambuddy()
    except (OSError, ValueError) as e:
        app.logger.warning("Bambuddy-Abruf fehlgeschlagen: %s", e)
        return settings_page("filamente", bb_err=str(e)), 502
    if result is None:
        return settings_page("filamente", bb_busy=True), 409
    added, updated, removed, skipped = result
    return settings_page("filamente", bb_added=added, bb_updated=updated, bb_removed=removed, bb_skipped=skipped)


# --- Spoolman (optional): Sorten, Farben, Bestand und Preise übernehmen ------
# PleasePrintit bleibt die Grundlage: Was Spoolman nicht liefert, bleibt, wie es ist.

@app.post("/settings/spoolman")
def save_spoolman():
    url = request.form.get("spoolman_url", "").strip().rstrip("/")[:300]
    if url and not valid_http_url(url):
        abort(400, _("Bitte einen Link mit http:// oder https:// eingeben."))
    with db() as con:
        if url != text_setting(con, "spoolman_url"):   # neue Adresse: erst wieder von Hand importieren, dann gilt der Zeitplan
            put_setting(con, "spoolman_synced", "")
            put_setting(con, "spoolman_sync_state", "")
        put_setting(con, "spoolman_url", url)
        if not url:   # ohne Spoolman bleibt nichts ausgeblendet
            con.execute("UPDATE colors SET empty = 0, spoolman_has_stock = 0")
    return redirect(url_for("settings", tab="verbindungen") + "#spoolman")


@app.post("/settings/spoolman/sync-settings")
def save_spoolman_sync():
    minutes = request.form.get("minutes", "")
    if not re.fullmatch(r"[0-9]{1,5}", minutes) or int(minutes) > 10080:
        abort(400)
    price = request.form.get("price", "max")
    if price not in (*SPOOLMAN_PRICE, "off"):
        abort(400)
    with db() as con:
        put_setting(con, "spoolman_sync_minutes", int(minutes))
        put_setting(con, "spoolman_price", price)
        put_setting(con, "spoolman_price_down", "1" if request.form.get("price_down") else "")
    return redirect(url_for("settings", tab="filamente") + "#spoolman-sync")


def spoolman_get(url, path):
    """Wie bei Bambuddy: Die Adresse setzt nur die Werkstatt, Spoolman steht meist im Heimnetz."""
    req = urllib.request.Request(url + "/api/v1/" + path, headers={"User-Agent": "PleasePrintit"})
    with ntfy._open(req, timeout=10) as r:
        return json.loads(r.read(5_000_000))


def fetch_spoolman(url):
    """→ (alle Spulen samt archivierten, Währungskürzel oder "")."""
    spools = spoolman_get(url, "spool?allow_archived=true")
    if not isinstance(spools, list):
        raise ValueError("unexpected answer")
    try:
        currency = str(json.loads(spoolman_get(url, "setting/currency")["value"])).upper()
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        currency = ""   # ohne bekannte Währung werden keine Preise übernommen
    return spools, currency


def number(v):
    return v if type(v) in (int, float) and 0 <= v < 10**9 else None


def spool_material(con, f):
    """Sorte für ein Spoolman-Filament → (Name, Dichte) oder (None, None).
    Reihenfolge: schon vorhandene Sorte gleichen Namens, dann bekannte Sorte, sonst der Name aus Spoolman
    (z. B. „PLA Basic“, Issue #29) mit der Dichte aus Spoolman."""
    raw = " ".join(str(f.get("material") or "").split())[:40]
    if not raw or raw.casefold() == RANDOM.casefold():
        return None, None
    local = con.execute("SELECT name, density FROM filaments WHERE name = ? COLLATE NOCASE", (raw,)).fetchone()
    if local:
        return local["name"], local["density"]
    if kind_ := spool_type(raw, None):
        return kind_, FILAMENT_TYPES[kind_]
    d = number(f.get("density"))
    return raw, d if d and 0.3 <= d <= 3 else FILAMENT_TYPES["PLA"]


def spool_hex(f):
    """Farbe der Spule; Mehrfarben-Filamente (nur multi_color_hexes) zeigen ihre erste Farbe."""
    raw = f.get("color_hex") or str(f.get("multi_color_hexes") or "").split(",")[0]
    rgb = "#" + str(raw).strip()[:6].lower()
    return rgb if HEX_RE.match(rgb) else None


SPOOLMAN_PRICE = {"max": max, "avg": lambda v: round(sum(v) / len(v), 2), "min": min}


def add_spoolman(con, spools, with_prices):
    """→ (neue Farben, geänderte Preise, leere Farben, übersprungene Spulen als Text).
    Farben aus Spoolman merken sich die Spoolman-Filament-ID: Umbenennen erzeugt keine Doppelten, und was aus
    Spoolman ganz verschwindet, wird ausgeblendet. Von Hand angelegte Farben ohne Gegenstück bleiben, wie sie sind."""
    colors, prices, skipped, in_stock, sids, seen = {}, {}, set(), set(), {}, set()
    densities = {}
    for sp in spools:
        f = sp.get("filament") if isinstance(sp, dict) else None
        if not isinstance(f, dict):
            continue
        sid = f.get("id") if type(f.get("id")) is int else None
        seen.add(sid)
        kind_, density = spool_material(con, f)
        rgb = spool_hex(f)
        name = str(f.get("name") or "").strip()[:40] or rgb
        left, used_up = number(sp.get("remaining_weight")), sp.get("archived") is True
        used_up = used_up or left == 0
        if not kind_ or not name or name.casefold() == RANDOM.casefold():
            if not used_up:
                skipped.add(" ".join(str(f[k]) for k in ("material", "name") if f.get(k))[:80] or "?")
            continue
        densities.setdefault(kind_, density)
        key = (kind_, name.casefold())
        old = colors.get(key, (name, None, True))
        colors[key] = (old[0], old[1] or rgb, old[2] and used_up)
        if sid is not None:
            sids.setdefault(sid, key)
        if left and not used_up:
            in_stock.add(key)
        price = number(sp.get("price"))
        price = number(f.get("price")) if price is None else price
        weight = number(sp.get("initial_weight")) or number(f.get("weight"))
        if price and weight and not used_up and 0 < (per_kg := round(price / weight * 1000, 2)) <= 1000:
            prices.setdefault(kind_, []).append(per_kg)

    def filament_id(kind_):
        con.execute("INSERT OR IGNORE INTO filaments (name, density) VALUES (?, ?)", (kind_, densities[kind_]))
        return con.execute("SELECT id FROM filaments WHERE name = ?", (kind_,)).fetchone()[0]

    def local():
        return {(r["filament"], r["name"].casefold()): r for r in con.execute(
            "SELECT c.id, c.name, c.spoolman_id, f.name AS filament FROM colors c "
            "JOIN filaments f ON f.id = c.filament_id")}

    # Umbenannt oder andere Sorte in Spoolman: dieselbe Farbe nachziehen (Aufträge behalten ihren alten Text)
    have = local()
    for row in list(have.values()):
        key = sids.get(row["spoolman_id"])
        if key and key != (row["filament"], row["name"].casefold()) and key not in have:
            name, rgb, _empty = colors[key]
            con.execute("UPDATE colors SET name = ?, hex = COALESCE(?, hex), filament_id = ? WHERE id = ?",
                        (name, rgb, filament_id(key[0]), row["id"]))
            have = local()
    key_sid = {key: sid for sid, key in sids.items()}
    added = 0
    for key, (name, rgb, empty) in colors.items():
        if key in have:
            if have[key]["spoolman_id"] is None and key in key_sid:   # passende Farbe gehört ab jetzt zu Spoolman
                con.execute("UPDATE colors SET spoolman_id = ? WHERE id = ?", (key_sid[key], have[key]["id"]))
            continue
        if empty or not rgb:
            if not empty:
                skipped.add(f"{key[0]} {name}"[:80])
            continue
        con.execute("INSERT INTO colors (filament_id, name, hex, spoolman_id) VALUES (?, ?, ?, ?)",
                    (filament_id(key[0]), name, rgb, key_sid.get(key)))
        added += 1
    empties = 0
    for key, row in local().items():
        match = colors.get(key)
        # nicht in Spoolman → sichtbar; aus Spoolman ganz entfernt (gemerkte ID fehlt) → ausgeblendet
        empty = bool(match[2]) if match else row["spoolman_id"] is not None and row["spoolman_id"] not in seen
        con.execute("UPDATE colors SET empty = ?, spoolman_has_stock = ? WHERE id = ?",
                    (empty, key in in_stock, row["id"]))
        empties += empty
    updated = 0
    pick = SPOOLMAN_PRICE.get(text_setting(con, "spoolman_price") or "max")
    down = bool(text_setting(con, "spoolman_price_down"))
    for kind_, values in prices.items() if with_prices and pick else ():
        price = pick(values)
        # Ein Bambuddy-Preis in einer früheren Währung ist kein gültiger Vergleichswert.
        updated += con.execute("UPDATE filaments SET price_kg = ?, bambuddy_price = 0, bambuddy_price_currency = NULL "
                               "WHERE name = ? AND (price_kg IS NULL OR price_kg < ? OR (? AND price_kg != ?) OR "
                               "(bambuddy_price_currency IS NOT NULL AND bambuddy_price_currency != ?))",
                               (price, kind_, price, down, price, workshop_currency(con))).rowcount
    return added, updated, empties, sorted(skipped)


SPOOLMAN_SYNC = threading.Lock()


def sync_spoolman(scheduled=False):
    """Spoolman abgleichen. Der Zeitplan greift erst, nachdem einmal von Hand importiert wurde (spoolman_synced).
    → (neue Farben, Preise, leere Farben, übersprungen, gleiche Währung, Währung) oder None (läuft schon / nicht dran)."""
    if not SPOOLMAN_SYNC.acquire(blocking=False):
        return None
    try:
        with WRITE, db() as con:
            url, epoch = text_setting(con, "spoolman_url"), text_setting(con, "session_epoch")
            minutes, attempted = setting(con, "spoolman_sync_minutes"), time.time()
            if not url or (scheduled and (not text_setting(con, "spoolman_synced") or not minutes
                                          or attempted < setting(con, "spoolman_last_attempt") + minutes * 60)):
                return None
            put_setting(con, "spoolman_last_attempt", attempted)
        try:
            spools, currency = fetch_spoolman(url)
            with WRITE, db() as con:
                if url != text_setting(con, "spoolman_url") or epoch != text_setting(con, "session_epoch"):
                    return None   # während des Abrufs geändert
                same = currency == workshop_currency(con)
                result = add_spoolman(con, spools, same)
                put_setting(con, "spoolman_synced", "1")
                put_setting(con, "spoolman_sync_state", "ok")
                return (*result, same, currency)
        except (OSError, ValueError, http.client.HTTPException):
            with WRITE, db() as con:
                if url == text_setting(con, "spoolman_url"):
                    put_setting(con, "spoolman_sync_state", "failed")
            raise
    finally:
        SPOOLMAN_SYNC.release()


def run_spoolman_sync():
    while True:
        try:
            sync_spoolman(scheduled=True)
        except Exception:
            app.logger.exception("Automatischer Spoolman-Abruf fehlgeschlagen")
        time.sleep(5)


@app.post("/settings/spoolman/import")
def import_spoolman():
    with db() as con:
        if not text_setting(con, "spoolman_url"):
            abort(400)
    try:
        result = sync_spoolman()
    except (OSError, ValueError, http.client.HTTPException) as e:
        app.logger.warning("Spoolman-Abruf fehlgeschlagen: %s", e)
        return settings_page("filamente", sm_err=str(e)), 502
    if result is None:
        abort(409, _("Die Einstellungen wurden während des Abrufs geändert."))
    added, updated, empties, skipped, same, currency = result
    return settings_page("filamente", sm_added=added, sm_updated=updated, sm_empty=empties,
                         sm_skipped=skipped, sm_currency=None if same else currency or "?")


@app.post("/settings/filaments")
def add_filament():
    name = request.form.get("name", "")
    if name not in FILAMENT_TYPES:
        abort(400)
    with db() as con:   # schon vorhanden → nichts tun (Name ist UNIQUE)
        con.execute("INSERT OR IGNORE INTO filaments (name, density) VALUES (?, ?)", (name, FILAMENT_TYPES[name]))
        con.execute("DELETE FROM bambuddy_exclusions WHERE filament = ? AND color = ''", (name.casefold(),))
    return redirect(url_for("settings", tab="filamente"))


@app.post("/settings/filaments/<int:fid>/delete")
def delete_filament(fid):
    with db() as con:
        row = con.execute("SELECT name FROM filaments WHERE id = ?", (fid,)).fetchone()
        if row:
            con.execute("INSERT OR IGNORE INTO bambuddy_exclusions (filament, color) VALUES (?, '')",
                        (row["name"].casefold(),))
            con.execute("DELETE FROM filaments WHERE id = ?", (fid,))   # Farben fallen mit weg (CASCADE)
    return redirect(url_for("settings", tab="filamente"))


@app.post("/settings/filaments/<int:fid>/price")
def save_filament_price(fid):
    density = form_num("density", 0, 10) or None
    price = form_num("price_kg", 0, MAX_FILAMENT_PRICE) or None   # leer oder 0 = nicht gesetzt
    original = form_num("original_price_kg", 0, MAX_FILAMENT_PRICE) or None
    with db() as con:
        # Ein Dichte-Update darf keinen inzwischen synchronisierten Preis zurücksetzen.
        if "original_price_kg" in request.form and price == original:
            con.execute("UPDATE filaments SET density = ? WHERE id = ?", (density, fid))
        else:
            con.execute("UPDATE filaments SET density = ?, price_kg = ?, "
                        "bambuddy_price = 0, bambuddy_price_currency = NULL WHERE id = ?",
                        (density, price, fid))
    return redirect(url_for("settings", tab="filamente"))


@app.post("/settings/filaments/<int:fid>/colors")
def add_color(fid):
    name = request.form.get("name", "").strip()[:40]
    hex_ = request.form.get("hex", "")
    if not name or not HEX_RE.match(hex_) or name.lower() == RANDOM.lower():
        abort(400)
    with db() as con:
        row = con.execute("SELECT name FROM filaments WHERE id = ?", (fid,)).fetchone()
        if not row:
            abort(404)
        con.execute("INSERT INTO colors (filament_id, name, hex) VALUES (?, ?, ?)", (fid, name, hex_.lower()))
        key = name.casefold()
        con.execute("DELETE FROM bambuddy_exclusions WHERE filament = ? AND color = ?", (row["name"].casefold(), key))
        imported = con.execute("SELECT id, name FROM colors WHERE filament_id = ? AND bambuddy_owned", (fid,)).fetchall()
        con.executemany("UPDATE colors SET bambuddy_stock = 'shadowed' WHERE id = ?",
                        ((color["id"],) for color in imported if color["name"].casefold() == key))
    return redirect(url_for("settings", tab="filamente"))


@app.post("/settings/colors/<int:cid>/delete")
def delete_color(cid):
    with db() as con:
        row = con.execute("SELECT f.name AS filament, c.name FROM colors c "
                          "JOIN filaments f ON f.id = c.filament_id WHERE c.id = ?", (cid,)).fetchone()
        if row:
            con.execute("INSERT OR IGNORE INTO bambuddy_exclusions (filament, color) VALUES (?, ?)",
                        (row["filament"].casefold(), row["name"].casefold()))
            con.execute("DELETE FROM colors WHERE id = ?", (cid,))
    return redirect(url_for("settings", tab="filamente"))
