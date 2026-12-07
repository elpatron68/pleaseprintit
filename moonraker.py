"""Creality K2 über Moonraker: Status lesen und ein fertiges G-code ablegen. Nur Standardbibliothek.
Die Adresse setzt nur die Werkstatt (Einstellungen → Drucker), oft eine IP im Heimnetz.
Bewusst ohne SSRF-Sperre wie in preview.py, aber ohne Weiterleitungen: Es geht nur an genau diese Adresse.
Moonraker slicet nicht und wählt kein CFS-Fach. Das übernimmt creality.py nach dem Hochladen."""
import json
import logging
import os
import re
import secrets
import threading
import time
import urllib.request
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit

log = logging.getLogger("moonraker")

STATUS_TIMEOUT = 3
UPLOAD_TIMEOUT = 90
CACHE_S = 15
BUSY = {"printing", "paused"}
_NAME = re.compile(r"[^A-Za-z0-9._-]+")


class PrinterError(Exception):
    """code: offline | busy | http | bad. detail ist eine kurze Meldung ohne Zugangsdaten."""

    def __init__(self, code, detail=""):
        self.code = code
        self.detail = (detail or "")[:300]
        super().__init__(code)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_open = urllib.request.build_opener(_NoRedirect).open
_cache = {}
_PATH_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._~-")
_lock = threading.Lock()


def base_url(url):
    """Normalisierte Basisadresse oder None. Kein Benutzer, keine Abfrage, kein Fragment."""
    try:
        p = urlsplit((url or "").strip())
        p.port
    except ValueError:
        return None
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password or p.query or p.fragment:
        return None
    path = p.path.rstrip("/")
    if path and not all(seg and set(seg) <= _PATH_CHARS for seg in path.split("/")[1:]):   # ohne Regex (Code-Scanning)
        return None
    return urlunsplit((p.scheme, p.netloc, path, "", ""))


def gcode_name(link_id, original):
    """auftrag-<id>-<name>.gcode, oder None wenn es keine .gcode-Datei ist."""
    base = (original or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not base.lower().endswith(".gcode") or base.lower().endswith(".gcode.gcode"):
        return None
    stem = _NAME.sub("_", base[:-6]).strip("._-")[:80]
    if not stem:
        stem = "druck"
    return f"auftrag-{int(link_id)}-{stem}.gcode"


def parse_status(body):
    """Moonraker-Antwort von objects/query → Zustand, Dateiname, Fortschritt 0…1."""
    result = body.get("result", body) if isinstance(body, dict) else {}
    status = result.get("status") if isinstance(result, dict) else {}
    status = status if isinstance(status, dict) else {}
    stats = status.get("print_stats") if isinstance(status.get("print_stats"), dict) else {}
    disp = status.get("display_status") if isinstance(status.get("display_status"), dict) else {}
    progress = disp.get("progress")
    if isinstance(progress, bool) or not isinstance(progress, (int, float)):
        progress = None
    else:
        progress = max(0.0, min(1.0, float(progress)))
    state = stats.get("state") if isinstance(stats.get("state"), str) else ""
    filename = stats.get("filename") if isinstance(stats.get("filename"), str) else ""
    percent = None if progress is None else round(progress * 100)
    return {"state": state, "filename": filename, "progress": progress, "percent": percent}


def parse_info(body):
    """Antwort von /server/info → Moonraker-Version und Klippy-Zustand."""
    result = body.get("result", body) if isinstance(body, dict) else {}
    result = result if isinstance(result, dict) else {}
    version = result.get("moonraker_version") if isinstance(result.get("moonraker_version"), str) else ""
    klippy = result.get("klippy_state") if isinstance(result.get("klippy_state"), str) else ""
    return {"version": version, "klippy": klippy}


def _message(raw):
    try:
        body = json.loads(raw.decode(errors="replace") or "{}")
    except (json.JSONDecodeError, AttributeError, UnicodeError):
        return ""
    err = body.get("error") if isinstance(body, dict) else None
    if isinstance(err, dict):
        return str(err.get("message") or "")[:300]
    if isinstance(err, str):
        return err[:300]
    return ""


def _request(base, api_key, path, data=None, headers=None, method=None):
    hdrs = {"User-Agent": "PleasePrintit", **(headers or {})}
    if api_key:
        hdrs["X-Api-Key"] = api_key
    return urllib.request.Request(base + path, data=data, headers=hdrs, method=method)


def upload_body(filename, start=True):
    """Multipart-Rahmen für /server/files/upload: (Content-Type, Kopf, Ende); die Datei kommt dazwischen.
    start=False legt nur ab, das CFS-Fach kommt danach."""
    boundary = "----PleasePrintit" + secrets.token_hex(8)
    b = boundary.encode()
    safe = quote(filename, safe="")
    flag = b"true" if start else b"false"
    head = (b"--" + b + b"\r\n" + b'Content-Disposition: form-data; name="root"\r\n\r\ngcodes\r\n'
            + b"--" + b + b"\r\n" + b'Content-Disposition: form-data; name="print"\r\n\r\n' + flag + b"\r\n"
            + b"--" + b + b"\r\n"
            + f'Content-Disposition: form-data; name="file"; filename="{safe}"\r\n'.encode()
            + b"Content-Type: application/octet-stream\r\n\r\n")
    return "multipart/form-data; boundary=" + boundary, head, b"\r\n--" + b + b"--\r\n"


def _read(req, timeout):
    host = urlsplit(req.full_url).netloc
    try:
        with _open(req, timeout=timeout) as r:
            raw = r.read(1_000_000)
    except HTTPError as e:
        msg = _message(e.read(8000)) or f"HTTP {e.code}"
        log.warning("Moonraker %s: %s", host, msg)
        raise PrinterError("http", msg) from None
    except (OSError, ValueError) as e:
        reason = e.reason if isinstance(e, URLError) and not isinstance(e, HTTPError) else e
        log.warning("Moonraker %s nicht erreichbar: %s", host, reason)
        raise PrinterError("offline") from None
    try:
        body = json.loads(raw.decode() or "{}")
    except json.JSONDecodeError:
        raise PrinterError("bad") from None
    if isinstance(body, dict) and body.get("error"):
        raise PrinterError("http", _message(raw) or "error")
    return body


def forget():
    with _lock:
        _cache.clear()


def cached_status(url, api_key):
    """Zustand für die Oberfläche. Nicht erreichbar ist ein normales Ergebnis, keine Exception."""
    base = base_url(url)
    empty = {"configured": False, "ok": False, "state": "", "filename": "", "progress": None,
             "percent": None, "error": ""}
    if not base:
        return empty
    key = (base, api_key or "")
    now = time.monotonic()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_S:
            return hit[1]
    try:
        body = _read(_request(base, api_key, "/printer/objects/query?print_stats&display_status"), STATUS_TIMEOUT)
        view = {"configured": True, "ok": True, "error": "", **parse_status(body)}
    except PrinterError as e:
        view = {"configured": True, "ok": False, "state": "", "filename": "", "progress": None,
                "percent": None, "error": e.code}
    with _lock:
        _cache[key] = (time.monotonic(), view)
    return view


def check(base, api_key):
    """Verbindung prüfen. Wirft PrinterError, sonst {version, klippy}."""
    info = parse_info(_read(_request(base, api_key, "/server/info"), STATUS_TIMEOUT))
    if not info["version"] and not info["klippy"]:
        raise PrinterError("bad")
    return info


def _idle(base, api_key):
    """Wirft PrinterError('busy'), solange gedruckt oder pausiert wird."""
    status = parse_status(_read(
        _request(base, api_key, "/printer/objects/query?print_stats&display_status"), STATUS_TIMEOUT))
    if status["state"] in BUSY:
        raise PrinterError("busy", status["filename"])


def gcode_root(base, api_key):
    """Verzeichnis der G-codes auf dem Drucker. Am K2 liegt es unter /mnt/UDISK."""
    fallback = "/mnt/UDISK/printer_data/gcodes"
    try:
        body = _read(_request(base, api_key, "/server/files/roots"), STATUS_TIMEOUT)
    except PrinterError:
        return fallback
    result = body.get("result", body) if isinstance(body, dict) else None
    for root in result if isinstance(result, list) else []:
        path = root.get("path") if isinstance(root, dict) else None
        if path and root.get("name") == "gcodes" and isinstance(path, str) and path.startswith("/") and ".." not in path:
            return path.rstrip("/")
    return fallback


def upload(base, api_key, filename, path):
    """G-code nur ablegen, in Stücken aus der Datei path (nie ganz im Speicher). Der Start läuft über
    Crealitys WebSocket, damit das CFS-Fach gilt."""
    _idle(base, api_key)
    ctype, head, tail = upload_body(filename, start=False)

    def body():
        yield head
        with open(path, "rb") as f:
            while chunk := f.read(1 << 20):
                yield chunk
        yield tail

    size = len(head) + os.path.getsize(path) + len(tail)
    _read(_request(base, api_key, "/server/files/upload", data=body(),
                   headers={"Content-Type": ctype, "Content-Length": str(size)}, method="POST"), UPLOAD_TIMEOUT)
    forget()
