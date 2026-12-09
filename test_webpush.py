"""Selbsttest für Web Push (Verschlüsselung, VAPID, erlaubte Push-Dienste, Versand): python test_webpush.py."""
import io
import json
import struct
import urllib.error

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import webpush as wp

# --- Erlaubte Push-Dienste --------------------------------------------------
for ok in ("https://fcm.googleapis.com/fcm/send/abc:def", "https://updates.push.services.mozilla.com/wpush/v2/gAAA",
           "https://web.push.apple.com/QOx8pL7", "https://wns2-db5p.notify.windows.com/w/?token=BQYAAA",
           "https://fcm.googleapis.com:443/fcm/send/abc"):
    assert wp.valid_endpoint(ok), ok
for bad in ("http://fcm.googleapis.com/fcm/send/abc", "https://fcm.googleapis.com:8443/fcm/send/abc",
            "https://fcm.googleapis.com.evil.example/fcm/send/abc", "https://evilfcm.googleapis.com.example/x",
            "https://user@fcm.googleapis.com/fcm/send/abc", "https://127.0.0.1/fcm/send/abc",
            "https://localhost/fcm/send/abc", "https://notify.windows.com.evil.example/xyzxyz",
            "https://fcm.googleapis.com/fcm/send/a b", "https://FCM.googleapis.com/fcm/send/abc",
            "https://fcm.googleapis.com:0/fcm/send/abc", "https://[::1]/fcm/send/abc12345", "", None, 42,
            "https://fcm.googleapis.com/" + "x" * 1000):
    assert not wp.valid_endpoint(bad), bad

# --- RFC 8291, Anhang A: feste Testwerte -------------------------------------
# Öffentliche Beispielschlüssel aus RFC 8291, Anhang A (https://www.rfc-editor.org/rfc/rfc8291#appendix-A),
# keine Geheimnisse. Sie stehen hier, damit die Verschlüsselung byte-genau gegen den
# Standard geprüft wird. Secret-Scanner (GitGuardian) ignorieren diese Datei, siehe .gitguardian.yaml.
PLAIN = b"When I grow up, I want to be a watermelon"
AS_PRIV = "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"
UA_PRIV = "q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94"
UA_PUB = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
AUTH = "BTBZMqHH6r4Tts7J_aSIgg"
SALT = "DGv6ra1nlYgDCS1FRnbzlw"
EXPECTED = ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEq"
            "KK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")


def priv(b64):
    return ec.derive_private_key(int.from_bytes(wp.b64d(b64), "big"), ec.SECP256R1())


assert wp.valid_keys(UA_PUB, AUTH)
assert not wp.valid_keys(UA_PUB[:-4], AUTH)          # zu kurz
assert not wp.valid_keys(UA_PUB, AUTH + "AAAA")      # Geheimnis nicht 16 Byte
assert not wp.valid_keys("B" + "A" * 86, AUTH)       # kein Punkt auf der Kurve
assert not wp.valid_keys(None, AUTH)
assert wp.b64e(wp._raw(priv(UA_PRIV).public_key())) == UA_PUB
out = wp.encrypt(UA_PUB, AUTH, PLAIN, salt=wp.b64d(SALT), eph=priv(AS_PRIV))
assert wp.b64e(out) == EXPECTED, wp.b64e(out)


def decrypt(body, ua_priv, auth):
    """Gegenseite (Browser), unabhängig nachgebaut: Kopf lesen, Schlüssel ableiten, entschlüsseln."""
    salt, rs, idlen = body[:16], *struct.unpack("!IB", body[16:21])
    as_raw = body[21:21 + idlen]
    ua_raw = wp._raw(ua_priv.public_key())
    shared = ua_priv.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_raw))
    ikm = wp._hkdf(auth, b"WebPush: info\0" + ua_raw + as_raw, 32, shared)
    cek = wp._hkdf(salt, b"Content-Encoding: aes128gcm\0", 16, ikm)
    nonce = wp._hkdf(salt, b"Content-Encoding: nonce\0", 12, ikm)
    plain = AESGCM(cek).decrypt(nonce, body[21 + idlen:], None)
    assert rs == 4096 and plain.endswith(b"\x02")
    return plain[:-1]


assert decrypt(out, priv(UA_PRIV), wp.b64d(AUTH)) == PLAIN
other = wp.encrypt(UA_PUB, AUTH, PLAIN)              # echter Zufall: anderes Ergebnis, gleicher Inhalt
assert other != out and decrypt(other, priv(UA_PRIV), wp.b64d(AUTH)) == PLAIN

# --- VAPID ---------------------------------------------------------------------
pem = wp.new_key()
assert wp.usable_key(pem) and not wp.usable_key("kaputt") and not wp.usable_key("")
assert len(wp.b64d(wp.public_key(pem))) == 65
h = wp.vapid_header(pem, "https://fcm.googleapis.com/fcm/send/abc", "https://druck.example.de", now=1_000_000)
assert h.startswith("vapid t=") and h.endswith(", k=" + wp.public_key(pem))
jwt = h[len("vapid t="):h.index(",")]
head, claims, sig = jwt.split(".")
assert json.loads(wp.b64d(head)) == {"typ": "JWT", "alg": "ES256"}
assert json.loads(wp.b64d(claims)) == {"aud": "https://fcm.googleapis.com", "exp": 1_000_000 + 12 * 3600,
                                       "sub": "https://druck.example.de"}
raw = wp.b64d(sig)
assert len(raw) == 64
pub = wp._load(pem).public_key()
pub.verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
           f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))
try:
    pub.verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
               f"{head}.{claims}x".encode(), ec.ECDSA(hashes.SHA256()))
    raise AssertionError("falsche Signatur akzeptiert")
except InvalidSignature:
    pass

# --- Nachricht ---------------------------------------------------------------
p = wp.payload("T" * 300, "B" * 5000, "https://druck.example.de/entry/7", "entry-7")
assert len(p["title"]) == 200 and len(p["body"]) == wp.MAX_BODY and p["tag"] == "entry-7"
assert "tag" not in wp.payload("t", "b", "u")


# --- Versand (ohne Netz: Opener ersetzt) ------------------------------------------
class Opener:
    def __init__(self, answer):
        self.answer, self.reqs = answer, []

    def open(self, req, timeout):
        self.reqs.append(req)
        if isinstance(self.answer, Exception):
            raise self.answer
        return io.BytesIO(b"")


def http_error(code):
    return urllib.error.HTTPError("https://fcm.googleapis.com/x", code, "x", {}, io.BytesIO(b""))


sub = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "p256dh": UA_PUB, "auth": AUTH}
msg = wp.payload("Hallo", "Dein Druck ist fertig – „Vase“", "https://druck.example.de/entry/7")
wp._opener = op = Opener(None)
assert wp.send_now(sub, msg, pem, "https://druck.example.de") is None
req = op.reqs[0]
assert req.get_method() == "POST" and req.full_url == sub["endpoint"]
assert req.get_header("Content-encoding") == "aes128gcm" and req.get_header("Ttl") == str(wp.TTL)
assert req.get_header("Authorization").startswith("vapid t=")
assert json.loads(decrypt(req.data, priv(UA_PRIV), wp.b64d(AUTH))) == msg

assert wp.send_now(dict(sub, endpoint="https://127.0.0.1/x/abcdefghijkl"), msg, pem, "x") == "invalid endpoint"
assert len(op.reqs) == 1                             # ungültige Adresse: gar nicht erst verschickt
wp._opener = Opener(http_error(410))
assert wp.send_now(sub, msg, pem, "x") == "gone"
wp._opener = Opener(http_error(404))
assert wp.send_now(sub, msg, pem, "x") == "gone"
wp._opener = Opener(http_error(403))
assert wp.send_now(sub, msg, pem, "x") == "HTTP 403"
wp._opener = Opener(TimeoutError())
assert wp.send_now(sub, msg, pem, "x") == "TimeoutError"

gone = []
wp._opener = Opener(http_error(410))
assert wp.send_all([sub, dict(sub, endpoint=sub["endpoint"] + "2")], msg, pem, "x", gone.append) is None
assert gone == [sub["endpoint"], sub["endpoint"] + "2"]
wp._opener = Opener(http_error(500))
assert wp.send_all([sub], msg, pem, "x", gone.append) == "HTTP 500" and len(gone) == 2

# Weiterleitungen werden nie verfolgt
assert wp._NoRedirect().redirect_request(None, None, 302, "x", {}, "https://127.0.0.1/") is None
print("OK")
