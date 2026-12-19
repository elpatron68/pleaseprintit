"""Web Push: Nachrichten direkt an den Browser eines Geräts (Chrome, Edge, Firefox, Safari ab iOS 16.4).
Verschlüsselung nach RFC 8291 (aes128gcm), Absenderkennung per VAPID (RFC 8292). Nur `cryptography` und `requests`.
Gesendet wird nur an die Push-Dienste der Browserhersteller, damit sich darüber nichts ins Heimnetz schicken lässt."""
import base64
import json
import logging
import os
import struct
import time
from urllib.parse import urlsplit

import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

log = logging.getLogger("webpush")
# Google (Chrome, Android), Mozilla (Firefox), Apple (Safari), Microsoft (Edge)
HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "push.apple.com", "notify.windows.com")
LIMIT = {"title": 200, "body": 500, "url": 300}   # Zeichen; zusammen passen sie auch mit Umlauten und Emojis in einen Block
RECORD = 4096   # Größe eines Blocks; eine Nachricht passt immer in einen


def b64e(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def b64d(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def allowed(endpoint):
    """Nur https und nur die bekannten Push-Dienste (auch deren Unterdomänen)."""
    try:
        u = urlsplit(endpoint)
        host = u.hostname or ""
        return (u.scheme == "https" and "@" not in u.netloc and u.port in (None, 443) and len(endpoint) <= 600
                and any(host == h or host.endswith("." + h) for h in HOSTS))
    except ValueError:
        return False


def new_key():
    """Neuer Absenderschlüssel (privater Teil, 32 Byte)."""
    return ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value.to_bytes(32, "big")


def _private(raw):
    return ec.derive_private_key(int.from_bytes(raw, "big"), ec.SECP256R1())


def _public(key):
    return key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def public_key(raw):
    """Öffentlicher Schlüssel, den der Browser beim Anmelden braucht (base64url)."""
    return b64e(_public(_private(raw)))


def valid_keys(p256dh, auth):
    try:
        k, a = b64d(p256dh), b64d(auth)
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), k)
        return len(k) == 65 and len(a) == 16
    except (ValueError, TypeError):
        return False


def encrypt(data, p256dh, auth, as_private=None, salt=None):
    """RFC 8291: Nachricht für ein Gerät verschlüsseln. as_private und salt nur für den Test mit festen Werten."""
    ua_public = b64d(p256dh)
    key = as_private or ec.generate_private_key(ec.SECP256R1())
    as_public = _public(key)
    shared = key.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_public))
    salt = salt or os.urandom(16)
    ikm = HKDF(hashes.SHA256(), 32, b64d(auth), b"WebPush: info\0" + ua_public + as_public).derive(shared)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\0").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\0").derive(ikm)
    sealed = AESGCM(cek).encrypt(nonce, data + b"\x02", None)   # \x02 = letzter Block
    return salt + struct.pack(">IB", RECORD, len(as_public)) + as_public + sealed


def vapid_header(raw_key, endpoint, subject, now=None):
    """Authorization-Kopfzeile: ein 12 Stunden gültiges Token, mit dem Schlüssel unterschrieben."""
    u = urlsplit(endpoint)
    head = b64e(json.dumps({"typ": "JWT", "alg": "ES256"}).encode())
    body = b64e(json.dumps({"aud": f"{u.scheme}://{u.hostname}", "exp": int(now or time.time()) + 12 * 3600,
                            "sub": subject}).encode())
    r, s = decode_dss_signature(_private(raw_key).sign(f"{head}.{body}".encode(), ec.ECDSA(hashes.SHA256())))
    sig = b64e(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    return f"vapid t={head}.{body}.{sig}, k={public_key(raw_key)}"


def send(raw_key, subject, sub, payload):
    """Eine Nachricht an ein Gerät. → HTTP-Status, 0 bei Verbindungsfehler oder gesperrtem Ziel.
    404 und 410 heißen: das Abo gibt es nicht mehr."""
    if not allowed(sub["endpoint"]):
        return 0
    data = json.dumps({k: str(v)[:LIMIT.get(k, 300)] for k, v in payload.items()}, ensure_ascii=False).encode()   # Kürzen vor dem Verpacken: sonst bräche das JSON
    try:
        r = requests.post(sub["endpoint"], data=encrypt(data, sub["p256dh"], sub["auth"]), timeout=10, allow_redirects=False,
                          headers={"Authorization": vapid_header(raw_key, sub["endpoint"], subject),
                                   "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
                                   "TTL": "86400", "Urgency": "normal"})
    except requests.RequestException as e:
        log.warning("Web Push fehlgeschlagen: %s", type(e).__name__)
        return 0
    if r.status_code not in (200, 201, 202, 404, 410):
        log.warning("Web Push: Dienst antwortet mit %s", r.status_code)
    return r.status_code
