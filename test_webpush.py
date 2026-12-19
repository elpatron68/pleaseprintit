"""Selbsttest für Web Push: python test_webpush.py
Verschlüsselung gegen die Testwerte aus RFC 8291 (Anhang A), Rückweg, Unterschrift und erlaubte Ziele."""
import json

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import webpush as W

# 1. RFC 8291, Anhang A
as_priv = W._private(W.b64d("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"))
ua_pub = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
auth = "BTBZMqHH6r4Tts7J_aSIgg"
body = W.encrypt(b"When I grow up, I want to be a watermelon", ua_pub, auth, as_priv, W.b64d("DGv6ra1nlYgDCS1FRnbzlw"))
assert W.b64e(body) == ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6Tlz"
                        "AC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"), "RFC 8291"

# 2. Rückweg: das Gerät entschlüsselt, was wir schicken
ua = ec.generate_private_key(ec.SECP256R1())
ua_b = W._public(ua)
a = b"0123456789abcdef"
msg = json.dumps({"title": "Über uns", "body": "ä" * 500}, ensure_ascii=False).encode()
blob = W.encrypt(msg, W.b64e(ua_b), W.b64e(a))
salt, rs, idlen = blob[:16], int.from_bytes(blob[16:20], "big"), blob[20]
as_pub, sealed = blob[21:21 + idlen], blob[21 + idlen:]
assert rs == 4096 and idlen == 65
ikm = HKDF(hashes.SHA256(), 32, a, b"WebPush: info\0" + ua_b + as_pub).derive(
    ua.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub)))
plain = AESGCM(HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\0").derive(ikm)).decrypt(
    HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\0").derive(ikm), sealed, None)
assert plain == msg + b"\x02"
assert W.encrypt(b"x", W.b64e(ua_b), W.b64e(a)) != W.encrypt(b"x", W.b64e(ua_b), W.b64e(a)), "Salz und Schlüssel neu"

# 3. VAPID-Unterschrift stimmt und lässt sich mit dem öffentlichen Schlüssel prüfen
key = W.new_key()
h = W.vapid_header(key, "https://fcm.googleapis.com/fcm/send/abc", "https://druck.example.de", now=1000)
assert h.startswith("vapid t=") and h.endswith("k=" + W.public_key(key))
tok = h.split("t=")[1].split(",")[0]
head, claims, sig = tok.split(".")
c = json.loads(W.b64d(claims))
assert c == {"aud": "https://fcm.googleapis.com", "exp": 1000 + 43200, "sub": "https://druck.example.de"}
raw = W.b64d(sig)
assert len(raw) == 64
W._private(key).public_key().verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
                                    f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))

# 4. Ziele und Schlüssel
for ok in ("https://fcm.googleapis.com/fcm/send/x", "https://updates.push.services.mozilla.com/wpush/v2/x",
           "https://web.push.apple.com/x", "https://wns2-par02p.notify.windows.com/w/?token=x"):
    assert W.allowed(ok), ok
for bad in ("http://fcm.googleapis.com/x", "https://192.168.1.5/x", "https://fcm.googleapis.com.boese.example/x",
            "https://boese.example/fcm.googleapis.com", "https://user@fcm.googleapis.com/x", "https://fcm.googleapis.com:8443/x",
            "https://localhost/x", "https://:pw@fcm.googleapis.com/x", "ftp://fcm.googleapis.com/x", "", "https://notify.windows.com.evil.de/x"):
    assert not W.allowed(bad), bad
assert W.valid_keys(ua_pub, auth) and not W.valid_keys("abc", auth) and not W.valid_keys(ua_pub, "abc")
assert W.send(key, "https://x.example", {"endpoint": "https://192.168.1.5/x", "p256dh": ua_pub, "auth": auth}, {}) == 0
import requests
from unittest.mock import patch
class R: status_code = 201
with patch.object(requests, "post", return_value=R) as p:
    sub = {"endpoint": "https://fcm.googleapis.com/x", "p256dh": ua_pub, "auth": auth}
    assert W.send(key, "https://x.example", sub, {"title": "😀" * 900, "body": "ä" * 900, "url": "https://a.example/" + "x" * 900}) == 201
    assert len(p.call_args.kwargs["data"]) < 4096 + 100, "passt in einen Block"
print("ok")
