"""Web Push an Browser und installierte App (RFC 8030): Inhalt verschlüsselt nach RFC 8291 (aes128gcm),
Absender ausgewiesen per VAPID (RFC 8292). Nur Standardbibliothek und cryptography.

Die Zieladresse (Endpoint) schickt der Browser des Empfängers. Damit niemand den Server auf Geräte im Heimnetz
richten kann, sind nur die festen Push-Dienste der Browser erlaubt (wie bei Apprise: nur feste Zielserver)."""
import base64
import binascii
import json
import logging
import os
import struct
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

log = logging.getLogger("webpush")

# Push-Dienste von Chrome/Edge/Android (Google), Firefox (Mozilla), Safari/iOS (Apple), altes Edge (Microsoft)
HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com")
HOST_SUFFIXES = (".push.apple.com", ".notify.windows.com")
TTL = 24 * 3600          # so lange hebt der Push-Dienst eine Nachricht für ein ausgeschaltetes Gerät auf
MAX_BODY = 1500           # Zeichen im Text; eine Push-Nachricht darf verschlüsselt höchstens 4 KB groß sein


def b64e(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def valid_endpoint(url):
    """Nur https auf Port 443 zu einem der bekannten Push-Dienste, ohne Zugangsdaten in der Adresse."""
    if not isinstance(url, str) or not 20 <= len(url) <= 1000 or any(c <= " " or c == "\x7f" for c in url):
        return False
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return False
    host = u.hostname or ""
    return (u.scheme == "https" and port in (None, 443) and u.netloc in (host, host + ":443")
            and (host in HOSTS or host.endswith(HOST_SUFFIXES)))


# --- Schlüssel ------------------------------------------------------------

def new_key():
    """Neuer VAPID-Schlüssel (P-256) als PEM."""
    return ec.generate_private_key(ec.SECP256R1()).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


def _load(pem):
    return serialization.load_pem_private_key(pem.encode(), None)


def _raw(pub):
    return pub.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def usable_key(pem):
    try:
        return isinstance(_load(pem), ec.EllipticCurvePrivateKey)
    except (ValueError, TypeError):
        return False


def public_key(pem):
    """Öffentlicher Schlüssel als base64url: applicationServerKey im Browser und k= im VAPID-Header."""
    return b64e(_raw(_load(pem).public_key()))


def valid_keys(p256dh, auth):
    """Schlüssel eines Abos: 65 Byte P-256-Punkt und 16 Byte Geheimnis, beide base64url."""
    if not (isinstance(p256dh, str) and isinstance(auth, str) and len(p256dh) < 200 and len(auth) < 50):
        return False
    try:
        pub, secret = b64d(p256dh), b64d(auth)
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), pub)
    except (ValueError, TypeError, binascii.Error):
        return False
    return len(pub) == 65 and len(secret) == 16


# --- Verschlüsselung und Absender ----------------------------------------

def _hkdf(salt, info, length, ikm):
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(ikm)


def encrypt(p256dh, auth, data, salt=None, eph=None):
    """RFC 8291: Inhalt für genau dieses Abo verschlüsseln. salt und eph (Wegwerf-Schlüssel) nur für Tests."""
    ua_raw = b64d(p256dh)
    ua_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_raw)
    eph = eph or ec.generate_private_key(ec.SECP256R1())
    as_raw = _raw(eph.public_key())
    ikm = _hkdf(b64d(auth), b"WebPush: info\0" + ua_raw + as_raw, 32, eph.exchange(ec.ECDH(), ua_pub))
    salt = salt or os.urandom(16)
    cek = _hkdf(salt, b"Content-Encoding: aes128gcm\0", 16, ikm)
    nonce = _hkdf(salt, b"Content-Encoding: nonce\0", 12, ikm)
    body = AESGCM(cek).encrypt(nonce, data + b"\x02", None)   # 0x02 = letzter (einziger) Block, kein Padding
    return salt + struct.pack("!IB", 4096, len(as_raw)) + as_raw + body


def vapid_header(pem, endpoint, sub, now=None):
    """RFC 8292: signiertes JWT (ES256) für den Push-Dienst; sub = https-Adresse oder mailto: der Werkstatt."""
    u = urlsplit(endpoint)
    enc = lambda d: b64e(json.dumps(d, separators=(",", ":")).encode())   # noqa: E731
    head = enc({"typ": "JWT", "alg": "ES256"}) + "." + enc(
        {"aud": f"{u.scheme}://{u.netloc}", "exp": int(now or time.time()) + 12 * 3600, "sub": sub})
    r, s = decode_dss_signature(_load(pem).sign(head.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={head}.{b64e(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={public_key(pem)}"


def payload(title, body, url, tag=None):
    """Was der Service Worker anzeigt (static/sw.js)."""
    d = {"title": title[:200], "body": body[:MAX_BODY], "url": url}
    if tag:
        d["tag"] = tag
    return d


# --- Versand ----------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):   # nie woandershin folgen als zum geprüften Push-Dienst
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def send_now(sub, data, pem, vapid_sub):
    """Eine Nachricht an ein Abo (dict mit endpoint, p256dh, auth). → None (angekommen), "gone" (Abo gibt es nicht
    mehr, löschen) oder eine kurze Fehlermeldung. Der Endpoint steht nie im Log, er wirkt wie ein Zugang."""
    endpoint = sub["endpoint"]
    if not valid_endpoint(endpoint):
        return "invalid endpoint"
    host = urlsplit(endpoint).hostname
    try:
        body = encrypt(sub["p256dh"], sub["auth"], json.dumps(data, ensure_ascii=False).encode())
        req = urllib.request.Request(endpoint, data=body, method="POST", headers={
            "Content-Type": "application/octet-stream", "Content-Encoding": "aes128gcm",
            "TTL": str(TTL), "Urgency": "normal", "Authorization": vapid_header(pem, endpoint, vapid_sub)})
        with _opener.open(req, timeout=10) as r:
            r.read(1000)
        return None
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return "gone"
        log.warning("Web Push an %s abgelehnt: HTTP %s", host, e.code)
        return f"HTTP {e.code}"
    except Exception as e:   # noqa: BLE001 – ein Dienst darf die App nie stören
        log.warning("Web Push an %s fehlgeschlagen: %s", host, type(e).__name__)
        return type(e).__name__


def send_all(subs, data, pem, vapid_sub, on_gone=None):
    """An alle Geräte nacheinander; tote Abos meldet on_gone(endpoint). → erste Fehlermeldung oder None."""
    fail = None
    for s in subs:
        r = send_now(s, data, pem, vapid_sub)
        if r == "gone" and on_gone:
            on_gone(s["endpoint"])
        elif r and r != "gone":
            fail = fail or r
    return fail


def send(subs, data, pem, vapid_sub, on_gone=None):
    """Im Hintergrund, damit die Seite nicht wartet."""
    if subs:
        threading.Thread(target=send_all, args=(list(subs), data, pem, vapid_sub, on_gone), daemon=True).start()
