"""Selbsttest für Konten, Rechte, Status und Limits: python test_app.py (im App-Container)."""
import io
import json
import os
import re
import sqlite3
import struct
import tarfile
import tempfile
from unittest.mock import patch

tmp = tempfile.mkdtemp()
os.environ.update(SECRET_KEY="test", ADMIN_PASSWORD="adminpw", DB_PATH=os.path.join(tmp, "app.db"))
import app as A  # noqa: E402

A.app.config["WEBHOOK_WORKER"] = False   # kein Hintergrund-Thread im Test; webhook_run_once() ruft der Test selbst auf
A.app.config["CSRF_OFF"] = True   # die vielen Posts unten schicken keinen Token; der CSRF-Test ganz unten schaltet ihn ein
race_failures = []

STL = b"\0" * 80 + struct.pack("<I", 1) + struct.pack("<12fH", *[0.0] * 12, 0)


def client():
    return A.app.test_client()


def login(c, name, pw):
    return c.post("/login", data={"name": name, "password": pw})


def test_csrf_bei_anmeldung():
    with patch.dict(A.app.config, CSRF_OFF=False):
        c = client()
        assert login(c, "admin", "adminpw").status_code == 400
        with c.session_transaction() as s:
            assert not s.get("admin")
        page = c.get("/").get_data(as_text=True)
        tok = re.search(r'name="_csrf" value="([^"]+)"', page)[1]
        assert c.post("/login", data={"name": "admin", "password": "adminpw", "_csrf": "falsch"}).status_code == 400
        assert c.post("/login", data={"name": "admin", "password": "adminpw", "_csrf": tok}).status_code == 302
        with c.session_transaction() as s:
            assert s.get("admin") and s.get("csrf") and s["csrf"] != tok
        # Einladung und Reset melden ebenfalls an: ohne Token kein Login fremder Konten
        anon = client()
        assert anon.post("/invite/abcdefgh", data={"name": "x", "password": "12345678"}).status_code == 400
        assert anon.post("/reset/abcdefgh", data={"password": "12345678"}).status_code == 400
        page = anon.get("/forgot").get_data(as_text=True)
        tok = re.search(r'name="_csrf" value="([^"]+)"', page)[1]
        assert anon.post("/invite/abcdefgh", data={"_csrf": tok}).status_code == 404


def test_csrf_nach_anmeldung():
    c = client()
    with patch.dict(A.app.config, CSRF_OFF=True):
        assert login(c, "admin", "adminpw").status_code == 302
    with c.session_transaction() as s:
        assert s.get("csrf")
    with patch.dict(A.app.config, CSRF_OFF=False):
        assert c.post("/logout").status_code == 400
        with c.session_transaction() as s:
            s.pop("csrf")
        assert c.post("/logout").status_code == 400
        with c.session_transaction() as s:
            assert s.get("admin")


def test_admin_passwort_unicode():
    with patch.object(A, "ADMIN_PASSWORD", "paßwort"), patch.dict(A.app.config, CSRF_OFF=True):
        c = client()
        assert login(c, "admin", "paßwort").status_code == 302
        with c.session_transaction() as s:
            assert s.get("admin")


def test_csrf_unicode():
    c = client()
    with patch.dict(A.app.config, CSRF_OFF=True):
        assert login(c, "admin", "adminpw").status_code == 302
        c.get("/")
    with patch.dict(A.app.config, CSRF_OFF=False):
        assert c.post("/logout", data={"_csrf": "paßwort"}).status_code == 400
        with c.session_transaction() as s:
            assert s.get("admin")


test_csrf_bei_anmeldung()
test_csrf_nach_anmeldung()
test_admin_passwort_unicode()
test_csrf_unicode()


def token():
    return sqlite3.connect(A.DB).execute(
        "SELECT token FROM invites WHERE used_by IS NULL ORDER BY rowid DESC").fetchone()[0]


# Sicherheitsprüfungen laufen mit eigenen Daten und ohne externe Verbindungen.
def sicherheit_010():
    with A.db() as db:
        assert len(A.short_token(db, "invites")) >= 8
        db.execute("INSERT INTO invites (token) VALUES (?)", ("abcde",))
    assert client().get("/invite/ABCDE").status_code == 200


def sicherheit_018():
    with A.db() as db:
        uid = db.execute("INSERT INTO users (name, pw) VALUES (?, ?)", ("resettest", "x")).lastrowid
        first = A.new_reset(db, uid)
        second = A.new_reset(db, uid)
    assert client().get("/reset/" + first).status_code == 404
    assert client().get("/reset/" + second).status_code == 200


def sicherheit_019():
    import time
    groups = ["admin"]
    class SSO:
        def authorize_access_token(self):
            return {"userinfo": {"iss": "https://idp.example", "sub": "a", "groups": groups, "name": "sso"}}
    with patch.object(A, "OIDC_ISSUER", "https://idp.example"), \
         patch.object(A, "OIDC_GROUP_MAPPING", {"admin": ["admin"]}), \
         patch.object(A, "OIDC_AUTO_CREATE_USERS", True), patch.object(A, "oauth", type("O", (), {"sso": SSO()})()):
        c = client()
        assert c.get("/sso/callback").status_code == 302
        assert c.get("/settings").status_code == 200
        with c.session_transaction() as session:
            session["oidc_auth_time"] = int(time.time()) - 23 * 3600
        assert c.get("/settings").status_code == 200
        with c.session_transaction() as session:
            session["oidc_auth_time"] = int(time.time()) - 25 * 3600
        assert c.get("/settings").status_code != 200
        groups.clear()
        assert c.get("/sso/callback").status_code == 403
        assert c.get("/settings").status_code != 200


def sicherheit_020():
    with A.db() as db:
        uid = db.execute("INSERT INTO users (name, pw) VALUES (?, ?)",
                         ("sessiontest", A.generate_password_hash("password1"))).lastrowid
        tok = A.new_reset(db, uid)
    old = client()
    assert login(old, "sessiontest", "password1").status_code == 302
    fresh = client()
    assert fresh.post("/reset/" + tok, data={"password": "password2"}).status_code == 302
    assert fresh.get("/me").status_code == 200
    assert old.get("/me").status_code != 200


for _test in (sicherheit_010, sicherheit_018, sicherheit_019, sicherheit_020):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as _dir, patch.object(A, "DB", os.path.join(_dir, "test.db")):
        A.FAILS.clear()
        _test()
A.FAILS.clear()


admin = client()
assert login(admin, "admin", "falsch").status_code == 401
assert login(admin, "admin", "adminpw").status_code == 302

# Ohne Konto: nichts erreichbar, Einladung nur mit gültigem Token
anon = client()
for path in ("/img/1.png", "/models/1/file"):
    assert anon.get(path).status_code == 403, path
for path in ("/new", "/entry/1", "/users"):   # Seiten → Login mit Rücksprung
    r = anon.get(path)
    assert r.status_code == 302 and "next=" in r.headers["Location"], path
assert anon.post("/orders").status_code == 403
assert anon.get("/invite/gibtsnicht").status_code == 404

# Zwei Freunde per Einladung
admin.post("/users/invite")
t = token()
anna, ben = client(), client()
assert anna.post(f"/invite/{t}", data={"name": "admin", "password": "12345678"}).status_code == 400
assert anna.post(f"/invite/{t}", data={"name": "anna", "password": "kurz"}).status_code == 400
assert anna.post(f"/invite/{t}", data={"name": "anna", "password": "annapasswort"}).status_code == 302
assert ben.post(f"/invite/{t}", data={"name": "ben", "password": "benpasswort"}).status_code == 404, "Einladung doppelt nutzbar"
admin.post("/users/invite")
assert ben.post(f"/invite/{token()}", data={"name": "ANNA", "password": "benpasswort"}).status_code == 400, "Name doppelt"
assert ben.post(f"/invite/{token()}", data={"name": "ben", "password": "benpasswort"}).status_code == 302

# Passwort gehasht gespeichert
pw = sqlite3.connect(A.DB).execute("SELECT pw FROM users WHERE name = 'anna'").fetchone()[0]
assert "annapasswort" not in pw and pw.startswith("scrypt:")
assert login(client(), "anna", "annapasswort").status_code == 302
# Rücksprung nach dem Login (Link aus der Status-Mail), aber nie auf fremde Seiten
nx = client()
assert nx.post("/login", data={"name": "anna", "password": "annapasswort", "next": "/entry/7"}).headers["Location"].endswith("/entry/7")
for bad in ("//evil.example", "https://evil.example", "/\\evil.example", "/\t/evil.example", "/\n/evil.example"):
    loc = client().post("/login", data={"name": "anna", "password": "annapasswort", "next": bad}).headers["Location"]
    assert "evil" not in loc, bad
assert 'name="next" value="/entry/7"' in client().get("/?next=/entry/7").data.decode()

# Anna lädt hoch; Ben sieht davon nichts
r = anna.post("/orders", data={"model": (io.BytesIO(STL), "teil.stl"),
                               "requestor_note": "  " + "x" * 2001 + "  "},
              content_type="multipart/form-data")
assert r.status_code == 302
anna_id = int(r.headers["Location"].rsplit("/", 1)[1])
with A.db() as con:
    assert con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0] == "x" * 2000
assert anna.post(f"/entry/{anna_id}/requestor_note",
                 data={"requestor_note": "  Bitte erst nächste Woche drucken.  "}).status_code == 302
with A.db() as con:
    note = con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0]
assert note == "Bitte erst nächste Woche drucken."
assert note in anna.get(f"/entry/{anna_id}").get_data(as_text=True)
assert ben.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "Fremder Hinweis"}).status_code == 404
with A.db() as con:
    assert con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0] == note
assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "  "}).status_code == 302
with A.db() as con:
    assert con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0] is None
with A.db() as con:
    notification_settings = {key: A.text_setting(con, key) for key in ("notify_email", "notify_lang", "ntfy_url")}
    for key, value in (("notify_email", "workshop@example.org"), ("notify_lang", "en"),
                       ("ntfy_url", "https://ntfy.example.org/notes")):
        A.put_setting(con, key, value)
with patch.object(A.mail, "configured", return_value=True), patch.object(A.mail, "send") as note_mail, \
     patch.object(A.ntfy, "send") as note_push:
    assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "  Changed note  "}).status_code == 302
    assert "anna changed the note" in note_mail.call_args.args[0]["Subject"]
    assert "Changed note" in note_mail.call_args.args[0].get_body(("plain",)).get_content()
    assert note_push.call_args.args[2]["title"] == "anna changed the note"
    assert "Changed note" in note_push.call_args.args[2]["message"]
    note_mail.reset_mock(); note_push.reset_mock()
    assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "Changed note"}).status_code == 302
    assert not note_mail.called and not note_push.called
    assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": " "}).status_code == 302
    assert "anna removed the note" in note_mail.call_args.args[0]["Subject"]
    assert note_push.call_args.args[2]["title"] == "anna removed the note"
    note_mail.reset_mock(); note_push.reset_mock()
    assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": ""}).status_code == 302
    assert not note_mail.called and not note_push.called
with A.db() as con:
    for key, value in notification_settings.items():
        A.put_setting(con, key, value)
assert anon.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "Fremd"}).status_code == 403
assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": " y" + "x" * 2000 + " "}).status_code == 302
with A.db() as con:
    assert con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0] == "y" + "x" * 1999
note = '<script>alert("x")</script>'
assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": note}).status_code == 302
for c in (anna, admin):
    page = c.get(f"/entry/{anna_id}").get_data(as_text=True)
    assert '&lt;script&gt;alert(&#34;x&#34;)&lt;/script&gt;' in page and note not in page
with patch.dict(A.app.config, CSRF_OFF=False):
    assert anna.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "Ohne Token"}).status_code == 400
    with A.db() as con:
        assert con.execute("SELECT requestor_note FROM links WHERE id = ?", (anna_id,)).fetchone()[0] == note
    page = anna.get(f"/entry/{anna_id}").get_data(as_text=True)
    form = re.search(r'<form[^>]+action="/entry/' + str(anna_id) + r'/requestor_note"[^>]*>(.*?)</form>', page, re.S)
    csrf = re.search(r'name="_csrf" value="([^"]+)"', form[1])[1]
    assert anna.post(f"/entry/{anna_id}/requestor_note",
                     data={"requestor_note": "Mit Token", "_csrf": csrf}).status_code == 302
# Werkstatt darf auch ändern; der frühere Wortlaut bleibt im Verlauf sichtbar, der Freund wird benachrichtigt
with patch.object(A, "tell_friend") as told:
    assert admin.post(f"/entry/{anna_id}/requestor_note", data={"requestor_note": "Von der Werkstatt"}).status_code == 302
    assert told.called
with A.db() as con:
    last = con.execute("SELECT user_id, old, new FROM note_log WHERE link_id = ? ORDER BY id DESC LIMIT 1", (anna_id,)).fetchone()
assert tuple(last) == (None, "Mit Token", "Von der Werkstatt")
page = anna.get(f"/entry/{anna_id}").get_data(as_text=True)
assert "Verlauf (" in page and "Vorher" in page and "Von der Werkstatt" in page
invalid = anna.post("/orders", data={"requestor_note": note})
assert invalid.status_code == 400 and '&lt;script&gt;alert(&#34;x&#34;)&lt;/script&gt;' in invalid.get_data(as_text=True)

# Ungültige Eingaben dürfen weder Aufträge noch Einstellungen unlesbar machen.
def regress_002():
    for field in ("fill", "archive_days", "max_open"):
        for value in ("nan", "inf", "-inf"):
            assert admin.post("/settings/bed", data={field: value}).status_code == 400
    assert admin.get("/").status_code == 200


def regress_007():
    for value in ("²", str(2 ** 63), "9" * 5000):
        assert anna.post(f"/entry/{anna_id}/edit", data={"title": "x", "choice": "c:" + value}).status_code == 400
        assert admin.get("/", query_string={"user": value}).status_code == 200
        assert admin.post("/archive", data={"id": value}).status_code == 302
        assert A.parse_qty({"qty": value}) in (1, A.MAX_QTY)


def regress_009():
    assert A.DATE_RE.fullmatch("2026-12-15")
    assert not A.DATE_RE.fullmatch("２０２６-１２-１５")


def regress_014():
    with patch.object(A, "get_entry", side_effect=RuntimeError("geheimer Fehler")), \
            patch.object(A.app.logger, "error") as log:
        response = anna.get(f"/entry/{anna_id}")
    body = response.get_data(as_text=True)
    assert response.status_code == 500 and "Protokoll" in body and "geheimer Fehler" not in body
    reference = re.search(r"[0-9a-f]{16}", body)
    assert reference and any(reference.group() in str(call) for call in log.call_args_list)


def regress_023():
    for value in (2 ** 63, 2 ** 63 - 1):
        assert anna.get(f"/entry/{value}").status_code == 404
        assert anna.post(f"/entry/{value}/comment", data={"text": "x"}).status_code == 404


def regress_024():
    for url in ("http://[a/", "http://[::1/"):
        assert anna.post("/orders", data={"url": url}).status_code == 400


def regress_031():
    for path, field in (("/settings/bambuddy", "bambuddy_url"),
                        ("/settings/spoolman", "spoolman_url"), ("/settings/tip", "tip_url")):
        for url in ("http://[a/", "http://[::1/"):
            assert admin.post(path, data={field: url}).status_code == 400


regression_failures = []
for check in (regress_002, regress_007, regress_009, regress_014, regress_023, regress_024, regress_031):
    try:
        check()
    except Exception as exc:
        regression_failures.append(f"{check.__name__}: {type(exc).__name__}: {exc}")
assert not regression_failures, "\n".join(regression_failures)

anna.post(f"/links/{anna_id}/image", data={"image": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\0" * 20), "v.png")},
          content_type="multipart/form-data")
assert anna.get(f"/entry/{anna_id}").status_code == 200
assert 'id="homescreen"' in anna.get("/").data.decode() and 'id="homescreen"' not in client().get("/").data.decode()
assert anna.get(f"/models/{anna_id}/file").status_code == 200
anna_img = sqlite3.connect(A.DB).execute("SELECT image FROM links WHERE id = ?", (anna_id,)).fetchone()[0]
assert anna.get(f"/img/{anna_img}").status_code == 200
# Ersetzen: neuer Dateiname (sonst zeigt der Browser das alte Bild aus dem Cache), altes Bild wird gelöscht
anna.post(f"/links/{anna_id}/image", data={"image": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\1" * 20), "w.png")},
          content_type="multipart/form-data")
anna_img2 = sqlite3.connect(A.DB).execute("SELECT image FROM links WHERE id = ?", (anna_id,)).fetchone()[0]
assert anna_img2 != anna_img and not os.path.exists(os.path.join(A.IMAGES, anna_img)), (anna_img, anna_img2)
assert anna.get(f"/img/{anna_img2}").status_code == 200 and anna.get(f"/img/{anna_img}").status_code == 404
for path in (f"/entry/{anna_id}", f"/models/{anna_id}/file", f"/img/{anna_img2}"):
    assert ben.get(path).status_code == 404, path
assert b"teil" not in ben.get("/").data
assert ben.post(f"/links/{anna_id}/image", data={"image": (io.BytesIO(b"\x89PNG\r\n\x1a\n"), "x.png")},
                content_type="multipart/form-data").status_code == 404

# Titel nachträglich ändern: Besitzerin ja, Fremde nein (404), leer nicht (400)
assert anna.post(f"/links/{anna_id}/title", data={"title": "  Neuer Titel  "}).status_code == 302
assert "Neuer Titel" in anna.get(f"/entry/{anna_id}").data.decode()
assert ben.post(f"/links/{anna_id}/title", data={"title": "Hack"}).status_code == 404
assert anna.post(f"/links/{anna_id}/title", data={"title": "  "}).status_code == 400
assert "Neuer Titel" in anna.get(f"/entry/{anna_id}").data.decode()

# GitHub-Link im Fuß: nur für die Werkstatt
assert "github.com/neodk2004/pleaseprintit" in admin.get("/").data.decode()
assert "github.com" not in anna.get("/").data.decode()

# Nur die Werkstatt: Download, Status, Freunde verwalten
assert anna.get(f"/models/{anna_id}/file?download=1").status_code == 403
assert anna.post(f"/entry/{anna_id}/status", data={"status": "gedruckt"}).status_code == 403
assert anna.get("/users").status_code == 403
assert admin.get(f"/models/{anna_id}/file?download=1").status_code == 200
assert admin.post(f"/entry/{anna_id}/status", data={"status": "kaputt"}).status_code == 400
assert admin.post(f"/entry/{anna_id}/status", data={"status": "geplant"}).status_code == 302
assert b"geplant" in anna.get(f"/entry/{anna_id}").data

# Filter in der Werkstatt
home = admin.get("/?status=geplant&kind=file&q=teil").data.decode()
assert "teil" in home and "anna" in home
assert "teil" not in admin.get("/?status=gedruckt").data.decode()
assert "teil" not in admin.get("/?kind=link").data.decode()

# Limit offener Aufträge
A.MAX_OPEN = 2
assert ben.post("/orders", data={"url": "http://127.0.0.1/a"}).status_code == 302  # Vorschau blockiert, Auftrag ok
assert ben.post("/orders", data={"url": "http://127.0.0.1/b"}).status_code == 302
assert ben.post("/orders", data={"url": "http://127.0.0.1/c"}).status_code == 400
assert admin.post("/orders", data={"url": "http://127.0.0.1/d"}).status_code == 302  # Werkstatt ohne Limit
A.MAX_OPEN = 50
assert A.MAX_OPEN == 50, "Standard-Limit 50"
admin.post("/settings/bed", data={"max_open": "1"})   # einstellbar in Einstellungen → Werkstatt
assert ben.post("/orders", data={"url": "http://127.0.0.1/e"}).status_code == 400, "Limit aus den Einstellungen"
assert anna.post("/settings/bed", data={"max_open": "99"}).status_code == 403, "nur Werkstatt"
admin.post("/settings/bed", data={"max_open": ""})   # leer = Standard

# Speicherlimit
A.MAX_STORAGE = len(STL) + 10
assert anna.post("/orders", data={"model": (io.BytesIO(STL), "zwei.stl")},
                 content_type="multipart/form-data").status_code == 400
assert len(os.listdir(A.MODELS)) == 1, "abgelehnte Datei nicht gelöscht"

# Gesperrter Freund ist sofort draußen
anna_uid = sqlite3.connect(A.DB).execute("SELECT id FROM users WHERE name = 'anna'").fetchone()[0]
admin.post(f"/users/{anna_uid}/toggle")
assert anna.get("/new").status_code == 302   # gesperrt → zurück zum Login
assert login(client(), "anna", "annapasswort").status_code == 401

# Bremse gegen Passwort-Raten
A.FAILS.clear()
c = client()
for _ in range(A.MAX_FAILS):
    assert login(c, "admin", "falsch").status_code == 401
assert login(c, "admin", "adminpw").status_code == 429
other = A.app.test_client()
assert other.post("/login", data={"name": "admin", "password": "adminpw"},
                  environ_base={"REMOTE_ADDR": "203.0.113.9"}).status_code == 302, "Andere IP trotz Fehlversuchen gesperrt"
A.FAILS.clear()


def test_confirm_rotating_addresses():
    c = client()
    with c.session_transaction() as s:
        s["admin"] = True
    for route in ("/settings/backup/download", "/settings/backup/restore"):
        A.FAILS.clear()
        for i in range(A.MAX_FAILS):
            assert c.post(route, data={"password": "falsch"},
                          headers={"X-Forwarded-For": f"198.51.100.{i}"}).status_code == 403
        assert c.post(route, data={"password": "falsch"},
                      headers={"X-Forwarded-For": "198.51.100.100"}).status_code == 429
    A.FAILS.clear()
    for i in range(A.MAX_FAILS):
        route = ("/settings/backup/download", "/settings/backup/restore")[i % 2]
        assert c.post(route, data={"password": "falsch"},
                      headers={"X-Forwarded-For": f"198.51.100.{i}"}).status_code == 403
    assert c.post("/settings/backup/download", data={"password": "adminpw"},
                  headers={"X-Forwarded-For": "198.51.100.100"}).status_code == 429


def test_forgot_does_not_block_login():
    A.FAILS.clear()
    c = client()
    for _ in range(A.MAX_FAILS):
        assert c.post("/forgot", data={"who": "niemand"}).status_code == 200
    assert c.post("/forgot", data={"who": "niemand"}).status_code == 429
    assert c.post("/login", data={"name": "admin", "password": "adminpw"}).status_code == 302


for test_throttle in (test_confirm_rotating_addresses, test_forgot_does_not_block_login):
    test_throttle()
A.FAILS.clear()

# Schutz-Header; Importmap trägt die passende Nonce
r = admin.get(f"/entry/{anna_id}")
csp = r.headers["Content-Security-Policy"]
nonce = csp.split("'nonce-")[1].split("'")[0]
assert f'nonce="{nonce}"' in r.data.decode() and "frame-ancestors 'none'" in csp
assert "Strict-Transport-Security" not in r.headers   # lokal ohne HTTPS kein HSTS
A.app.config["SESSION_COOKIE_SECURE"] = True
assert "max-age" in admin.get("/").headers["Strict-Transport-Security"]
A.app.config["SESSION_COOKIE_SECURE"] = False

# Begleit-Header; das Symbol der Push-Nachricht darf auch die ntfy-Web-App (fremde Herkunft) laden
h = admin.get("/").headers
assert h["Cross-Origin-Opener-Policy"] == "same-origin-allow-popups"
assert h["Cross-Origin-Resource-Policy"] == "same-origin"
assert h["Permissions-Policy"] == "camera=(), geolocation=(), microphone=()"
assert "Clear-Site-Data" not in h
assert client().get("/static/icon-192.png").headers["Cross-Origin-Resource-Policy"] == "cross-origin"
# PWA-Manifest: Chrome rät von "any maskable" in einem Eintrag ab; jedes Icon gibt es einzeln für beide Zwecke
manifest = json.loads(client().get("/static/manifest.json").data)
assert manifest["id"] == manifest["start_url"] == "/"
assert {(i["sizes"], i["purpose"]) for i in manifest["icons"]} == {
    (s, p) for s in ("192x192", "512x512") for p in ("any", "maskable")}
for icon in manifest["icons"]:
    data = client().get(icon["src"]).data
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and "%dx%d" % struct.unpack(">II", data[16:24]) == icon["sizes"], icon
assert manifest["theme_color"] == manifest["background_color"] == "#f5f3ef", "Farbe wie --paper im hellen Design"
# Screenshots für den Installationsdialog: Chrome will mindestens einen breiten und einen schmalen,
# die angegebene Größe muss stimmen und die Seiten dürfen höchstens 1:2,3 sein
assert {s["form_factor"] for s in manifest["screenshots"]} == {"wide", "narrow"}
for shot in manifest["screenshots"]:
    r = client().get(shot["src"])
    data = r.data
    assert r.status_code == 200 and r.mimetype == shot["type"] == "image/webp", shot
    assert data[:4] == b"RIFF" and data[8:16] == b"WEBPVP8 " and shot["label"], shot
    w, h = (struct.unpack("<H", data[26:28])[0] & 0x3FFF, struct.unpack("<H", data[28:30])[0] & 0x3FFF)
    assert "%dx%d" % (w, h) == shot["sizes"] and max(w, h) / min(w, h) <= 2.3, shot
    assert (w > h) == (shot["form_factor"] == "wide"), shot
    assert len(data) < 100_000, "Screenshot komprimieren"
# Abmelden leert nur den Cache: "cookies" träfe auch Nachbar-Subdomains (SSO), "storage" die Hell/Dunkel-Wahl
weg = client()
login(weg, "admin", "adminpw")
assert weg.post("/logout").headers["Clear-Site-Data"] == '"cache"'

# Die Suche steckt in <search>
assert '<search class="search">' in admin.get("/").data.decode()

# --- Filamente, Farben, Druckbereich --------------------------------------
A.MAX_STORAGE, A.MAX_OPEN = 500 * 1024 * 1024, 100
con = sqlite3.connect(A.DB)
assert ben.get("/settings").status_code == 403
assert ben.post("/settings/filaments", data={"name": "PLA"}).status_code == 403
admin.post("/settings/filaments", data={"name": "PLA"})
admin.post("/settings/filaments", data={"name": "PLA"})          # doppelt → ignoriert
for bad in ("pla", "Holz-Mix", ""):                              # nur Sorten aus der Liste, kein Freitext
    assert admin.post("/settings/filaments", data={"name": bad}).status_code == 400, bad
assert con.execute("SELECT density FROM filaments WHERE name = 'PLA'").fetchone()[0] == 1.24, "Dichte vorausgefüllt"
page = admin.get("/settings?tab=filamente").data.decode()
assert "<option>PETG</option>" in page and "<option>PLA</option>" not in page, "nur noch fehlende Sorten"
assert '<select name="name" required' in page and "Neues Filament" not in page, "Auswahl statt Freitext"
fid = con.execute("SELECT id FROM filaments WHERE name = 'PLA'").fetchone()[0]
assert con.execute("SELECT COUNT(*) FROM filaments").fetchone()[0] == 1
assert admin.post(f"/settings/filaments/{fid}/colors", data={"name": "Rot", "hex": "red"}).status_code == 400
assert admin.post(f"/settings/filaments/{fid}/colors", data={"name": "Random", "hex": "#000000"}).status_code == 400
assert admin.post(f"/settings/filaments/{fid}/colors", data={"name": "Rot", "hex": "#FF0000"}).status_code == 302
cid = con.execute("SELECT id FROM colors WHERE name = 'Rot'").fetchone()[0]
page = ben.get("/new").data.decode()
assert f'value="r:{fid}"' in page and f'value="c:{cid}"' in page and "Random" in page

# Auswahl ist Pflicht, sobald Filamente existieren
assert ben.post("/orders", data={"url": "http://127.0.0.1/x"}).status_code == 400
assert ben.post("/orders", data={"url": "http://127.0.0.1/x", "choice": "c:999"}).status_code == 400
r = ben.post("/orders", data={"url": "http://127.0.0.1/rot", "choice": f"c:{cid}"})
rot_id = int(r.headers["Location"].rsplit("/", 1)[1])
r = ben.post("/orders", data={"url": "http://127.0.0.1/zufall", "choice": f"r:{fid}"})
zufall_id = int(r.headers["Location"].rsplit("/", 1)[1])
assert con.execute("SELECT filament, color, color_hex FROM links WHERE id = ?", (rot_id,)).fetchone() == ("PLA", "Rot", "#ff0000")
assert con.execute("SELECT color, color_hex FROM links WHERE id = ?", (zufall_id,)).fetchone() == ("Random", None)

# Entweder Link oder Datei
assert ben.post("/orders", data={"choice": f"r:{fid}"}).status_code == 400
assert ben.post("/orders", data={"url": "http://127.0.0.1/y", "choice": f"r:{fid}",
                                 "model": (io.BytesIO(STL), "a.stl")}, content_type="multipart/form-data").status_code == 400

# Farbe löschen: alter Auftrag behält seine Angabe
admin.post(f"/settings/colors/{cid}/delete")
assert b"Rot" in admin.get(f"/entry/{rot_id}").data
admin.post(f"/settings/filaments/{fid}/delete")
assert con.execute("SELECT COUNT(*) FROM colors").fetchone()[0] == 0

# Druckbereich: Freund wird bei zu großen Maßen abgewiesen, Drehen zählt, Werkstatt darf trotzdem
assert ben.post("/settings/bed", data={"bed_x": "256"}).status_code == 403
assert admin.post("/settings/bed", data={"bed_x": "abc"}).status_code == 400
admin.post("/settings/bed", data={"bed_x": "256", "bed_y": "256,5", "bed_z": "200"})
assert A.bed(sqlite3.connect(A.DB)) == (256.0, 256.5, 200.0)
big = {"url": "http://127.0.0.1/big", "dims_x": "100", "dims_y": "50", "dims_z": "250"}  # 250 hoch > 200, liegend ok
assert ben.post("/orders", data=big).status_code == 302, "gedreht passt es"
big.update(dims_x="300", dims_y="300")
assert ben.post("/orders", data=big).status_code == 400
assert admin.post("/orders", data=big).status_code == 302
assert con.execute("SELECT dims FROM links ORDER BY id DESC").fetchone()[0] == "300 × 300 × 250"
# --- Datei nachträglich hinterlegen, Ablehnungsgrund, Kosten ---------------
CUBE = b"\0" * 80 + struct.pack("<I", 12) + b"".join(struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0) for a, b, c in [
    ((0, 0, 0), (10, 10, 0), (10, 0, 0)), ((0, 0, 0), (0, 10, 0), (10, 10, 0)), ((0, 0, 10), (10, 0, 10), (10, 10, 10)),
    ((0, 0, 10), (10, 10, 10), (0, 10, 10)), ((0, 0, 0), (10, 0, 0), (10, 0, 10)), ((0, 0, 0), (10, 0, 10), (0, 0, 10)),
    ((10, 0, 0), (10, 10, 0), (10, 10, 10)), ((10, 0, 0), (10, 10, 10), (10, 0, 10)),
    ((10, 10, 0), (0, 10, 0), (0, 10, 10)), ((10, 10, 0), (0, 10, 10), (10, 10, 10)),
    ((0, 10, 0), (0, 0, 0), (0, 0, 10)), ((0, 10, 0), (0, 0, 10), (0, 10, 10))])
admin.post("/settings/filaments", data={"name": "PETG"})
pid = con.execute("SELECT id FROM filaments WHERE name = 'PETG'").fetchone()[0]
assert ben.post(f"/settings/filaments/{pid}/price", data={"price_kg": "20"}).status_code == 403
assert admin.post(f"/settings/filaments/{pid}/price", data={"price_kg": "abc"}).status_code == 400
admin.post(f"/settings/filaments/{pid}/price", data={"price_kg": "20", "density": "1,27"})
assert con.execute("SELECT price_kg, density FROM filaments WHERE id = ?", (pid,)).fetchone() == (20, 1.27)
admin.post("/settings/bed", data={"fill": "100"})
assert A.bed(sqlite3.connect(A.DB)) == (256.0, 256.5, 200.0), "Materialanteil löscht Druckbereich"
r = ben.post("/orders", data={"url": "http://127.0.0.1/wuerfel", "choice": f"r:{pid}"})
w_id = int(r.headers["Location"].rsplit("/", 1)[1])
cube = lambda: {"model": (io.BytesIO(CUBE), "wuerfel.stl")}  # noqa: E731
assert ben.post(f"/entry/{w_id}/model", data=cube(), content_type="multipart/form-data").status_code == 403
assert admin.post(f"/entry/{w_id}/model", data={"model": (io.BytesIO(b"kein stl"), "x.stl")},
                  content_type="multipart/form-data").status_code == 400
assert admin.post(f"/entry/{w_id}/model", data=cube(), content_type="multipart/form-data").status_code == 302
page = ben.get(f"/entry/{w_id}").data.decode()
assert "1 g" in page and "0,03 €" in page and "127.0.0.1/wuerfel" in page   # 1 cm³ × 1,27 × 100 % × 20 €/kg
old = con.execute("SELECT file FROM links WHERE id = ?", (w_id,)).fetchone()[0]
# Zweite Datei kommt dazu; Häkchen bestimmen den Preis; Löschen räumt die Platte auf
admin.post(f"/entry/{w_id}/model", data=cube(), content_type="multipart/form-data")
p1, p2 = [r[0] for r in con.execute("SELECT id FROM parts WHERE link_id = ? ORDER BY id", (w_id,))]
vol = lambda: con.execute("SELECT volume FROM links WHERE id = ?", (w_id,)).fetchone()[0]  # noqa: E731
assert os.path.exists(os.path.join(A.MODELS, old)) and round(vol(), 3) == 2
assert ben.post(f"/entry/{w_id}/parts", data={"priced": p1}).status_code == 403
assert ben.post(f"/entry/{w_id}/parts/{p2}/delete").status_code == 403
assert admin.post(f"/entry/{w_id}/parts", data={"priced": p2}).status_code == 302 and round(vol(), 3) == 1
assert ben.get(f"/models/{w_id}/file?part={p2}").data == CUBE
assert ben.get(f"/models/{w_id}/file?part=99999").status_code == 404
assert ben.get(f"/entry/{w_id}?part={p2}").status_code == 200
admin.post(f"/entry/{w_id}/parts", data={"priced": [p1, p2]})
assert admin.post(f"/entry/{w_id}/parts/{p1}/delete").status_code == 302
assert not os.path.exists(os.path.join(A.MODELS, old)) and round(vol(), 3) == 1, "gelöschte Datei"
# „Für dich gedruckt“: zählt nur Gedrucktes, Freund im Profil, Werkstatt in der Freundesliste
assert "0,03 €" not in ben.get("/me").data.decode()
was = con.execute("SELECT status FROM links WHERE id = ?", (w_id,)).fetchone()[0]
con.execute("UPDATE links SET status = 'gedruckt' WHERE id = ?", (w_id,)); con.commit()
assert "0,03 €" in ben.get("/me").data.decode() and "0,03 €" in admin.get("/users").data.decode()
con.execute("UPDATE links SET status = ? WHERE id = ?", (was, w_id)); con.commit()

admin.post(f"/entry/{w_id}/status", data={"status": "abgelehnt", "reason": "Zu komplex"})
page = ben.get(f"/entry/{w_id}").data.decode()
assert A.REASONS["Zu komplex"].split(" – ")[0] in page, "Freund liest den ausformulierten Satz"
# Ein-Klick-Ablehnung: Status aus der Adresse, Vorlage gewinnt vor Freitext
admin.post(f"/entry/{w_id}/status", data={"status": "geplant"})
admin.post(f"/entry/{w_id}/status?status=abgelehnt", data={"reason": "Modell fehlerhaft", "free": "egal"})
assert con.execute("SELECT status, reason FROM links WHERE id = ?", (w_id,)).fetchone() == ("abgelehnt", "Modell fehlerhaft")
admin.post(f"/entry/{w_id}/status?status=abgelehnt", data={"reason": "", "free": "Ruf mich kurz an"})
assert con.execute("SELECT reason FROM links WHERE id = ?", (w_id,)).fetchone()[0] == "Ruf mich kurz an"
assert "Ruf mich kurz an" in ben.get(f"/entry/{w_id}").data.decode(), "Freitext unverändert"
assert ben.post(f"/entry/{w_id}/status?status=abgelehnt", data={"reason": "Zu komplex"}).status_code == 403
admin.post(f"/entry/{w_id}/status", data={"status": "abgelehnt", "reason": "Zu komplex"})
admin.post(f"/entry/{w_id}/status", data={"status": "geplant", "reason": "Zu komplex"})
assert con.execute("SELECT reason FROM links WHERE id = ?", (w_id,)).fetchone()[0] is None
# --- Ablauf, Profil-E-Mail, Status-Mails ------------------------------------
flow = [s for s, in con.execute("SELECT status FROM status_log WHERE link_id = ? ORDER BY rowid", (w_id,))]
assert flow == ["neu", "abgelehnt", "geplant", "abgelehnt", "geplant"], flow
admin.post(f"/entry/{w_id}/status", data={"status": "geplant"})   # unverändert → kein neuer Eintrag
assert con.execute("SELECT COUNT(*) FROM status_log WHERE link_id = ?", (w_id,)).fetchone()[0] == 5
page = ben.get(f"/entry/{w_id}").data.decode()
assert "Eingereicht" in page and "Gedruckt" in page

assert admin.get("/me").status_code == 302, "Werkstatt hat kein Profil"
assert ben.get("/me").status_code == 200
assert ben.post("/me", data={"email": "kein-mail"}).status_code == 400
assert ben.post("/me", data={"email": "ben@example.org"}).status_code == 200
assert con.execute("SELECT email FROM users WHERE name = 'ben'").fetchone()[0] == "ben@example.org"

sent = []
A.mail.send = A.mail.send_now = lambda m: sent.append(m)   # statt Hintergrund-Versand mitschreiben
admin.post(f"/entry/{w_id}/status", data={"status": "gedruckt"})
assert not sent, "ohne SMTP_HOST darf nichts verschickt werden"
os.environ["SMTP_HOST"] = "smtp.example.org"
assert ben.post("/me/test").status_code == 200 and len(sent) == 1
admin.post(f"/entry/{w_id}/status", data={"status": "abgelehnt", "reason": "Zu komplex"})
m = sent[-1]
assert m["To"] == "ben@example.org" and "Abgelehnt" in m["Subject"] and "\n" not in m["Subject"]
html = m.get_body(("html",)).get_content()
friendly = A.REASONS["Zu komplex"].split(" – ")[0]
assert friendly in html and "cid:" in html and "/entry/" in html
assert friendly in m.get_body(("plain",)).get_content()
ben.post("/me", data={"email": ""})
admin.post(f"/entry/{w_id}/status", data={"status": "neu"})
assert len(sent) == 2, "nach Löschen der Adresse keine Mails mehr"
# Freund ohne Benachrichtigungsweg: Hinweis bei ihm, Kennzeichnung in der Freundesliste der Werkstatt
assert "Du bekommst keine Meldungen" in ben.get("/").data.decode() and "Du bekommst keine Meldungen" not in ben.get("/me").data.decode()
assert "keine Benachrichtigung" in admin.get("/users").data.decode()
assert "Du bekommst keine Meldungen" not in admin.get("/").data.decode(), "Werkstatt braucht den Hinweis nicht"
ben.post("/me", data={"email": "ben@example.org"})
assert "Du bekommst keine Meldungen" not in ben.get("/").data.decode(), "mit Adresse und Mailversand erreichbar"
assert "keine Benachrichtigung" not in admin.get("/users").data.decode()
# Mail-Stufen: „done“ = nur fertig/abgelehnt, „messages“ = keine Status-Mails; Nachrichten der Werkstatt kommen immer
assert 'name="level" value="all" checked' in ben.get("/me").data.decode(), "Standard: alles"
ben.post("/me", data={"email": "ben@example.org", "level": "unsinn"})
assert con.execute("SELECT notify_level FROM users WHERE name = 'ben'").fetchone()[0] == "all", "ungültige Stufe ignoriert"
ben.post("/me", data={"email": "ben@example.org", "level": "done"})
n = len(sent)
admin.post(f"/entry/{w_id}/status", data={"status": "geplant"})
assert len(sent) == n, "Stufe done: geplant ist kein Abschluss"
admin.post(f"/entry/{w_id}/status", data={"status": "gedruckt"})
assert len(sent) == n + 1, "Stufe done: gedruckt kommt an"
ben.post("/me", data={"email": "ben@example.org", "level": "messages"})
admin.post(f"/entry/{w_id}/status", data={"status": "abgelehnt", "reason": "Zu komplex"})
assert len(sent) == n + 1, "Stufe messages: keine Status-Mails"
admin.post(f"/entry/{w_id}/comment", data={"text": "Kurze Frage"})
assert len(sent) == n + 2 and "Nachricht" in sent[-1]["Subject"], "Nachrichten der Werkstatt immer"
ben.post("/me", data={"email": "ben@example.org", "level": "all"})
admin.post(f"/entry/{w_id}/status", data={"status": "neu"})
assert len(sent) == n + 3, "Stufe all: wieder jede Änderung"
ben.post("/me", data={"email": ""})
del sent[2:]   # Zählstand wie vor diesem Block

# ntfy und Apprise für Freunde: Server setzt die Werkstatt, der Freund nur Thema bzw. Apprise-Adresse
TG = "tgram://000000000:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/123456"
pushed = []
_real_ntfy_send, _real_push_send = A.ntfy.send, A.push.send
A.ntfy.send = lambda url, token, msg: pushed.append(("ntfy", url, token, msg))
A.push.send = lambda url, title, body: pushed.append(("apprise", url, title, body))
assert ben.post("/me", data={"ntfy_topic": "bens-druck-1234"}).status_code == 200
assert "Du bekommst keine Meldungen" in ben.get("/").data.decode(), "ntfy ohne Server der Werkstatt zählt nicht"
assert 'name="ntfy_topic"' not in ben.get("/me").data.decode()
with A.db() as con1:
    A.put_setting(con1, "ntfy_friends", "https://ntfy.example.org/")
assert "Du bekommst keine Meldungen" not in ben.get("/").data.decode()
assert 'name="ntfy_topic"' in ben.get("/me").data.decode()
assert ben.post("/me", data={"ntfy_topic": "a b"}).status_code == 400
for bad in ("json://192.168.1.1/x", "http://192.168.1.1/", "discord://1/abc?x=1", "tgram://"):
    assert ben.post("/me", data={"apprise_url": bad}).status_code == 400, bad
assert ben.post("/me", data={"apprise_url": TG}).status_code == 200
assert TG not in ben.get("/me").data.decode(), "Apprise-Adresse wird nie wieder angezeigt"
assert ben.post("/me", data={}).status_code == 200 and con.execute("SELECT apprise_url FROM users WHERE name = 'ben'").fetchone()[0] == TG, "leer = unverändert"
admin.post(f"/entry/{w_id}/status", data={"status": "geplant"})
assert [p[0] for p in pushed] == ["ntfy", "apprise"]
assert pushed[0][1] == "https://ntfy.example.org/bens-druck-1234" and pushed[0][2] is None
assert pushed[1][1] == TG and "Geplant" in pushed[1][2] and f"/entry/{w_id}" in pushed[1][3]
pushed.clear()
ben.post("/me", data={"level": "messages"})
admin.post(f"/entry/{w_id}/status", data={"status": "gedruckt"})
assert not pushed, "Stufe messages gilt für alle Wege"
admin.post(f"/entry/{w_id}/comment", data={"text": "Kurze Frage"})
assert len(pushed) == 2 and "Kurze Frage" in pushed[0][3]["message"]
pushed.clear()
ben.post("/me", data={"level": "all", "mute": "1"})
admin.post(f"/entry/{w_id}/status", data={"status": "neu"})
assert not pushed, "pausiert"
ben.post("/me", data={"level": "all", "clear_apprise": "1", "ntfy_topic": ""})
assert con.execute("SELECT apprise_url, ntfy_topic FROM users WHERE name = 'ben'").fetchone() == (None, None)
assert "Du bekommst keine Meldungen" in ben.get("/").data.decode()
with A.db() as con2:
    A.put_setting(con2, "ntfy_friends", "")
assert admin.post("/settings/ntfy", data={"ntfy_friends": "ftp://x"}).status_code == 400
A.ntfy.send, A.push.send = _real_ntfy_send, _real_push_send
# Mail an die Werkstatt bei neuem Auftrag eines Freundes
order = {"url": "https://www.printables.com/model/1", "title": "Haken", "choice": f"r:{pid}"}
seen_creds = []
def fake_preview(url, creds=None):   # kein Netzabruf im Test
    seen_creds.append(creds)
    return {"error": None, "title": None, "site": None, "image": None}
real_preview, A.preview = A.preview, fake_preview
ben.post("/orders", data=order)
assert len(sent) == 2, "ohne Adresse keine Werkstatt-Mail"
assert ben.post("/settings/notify", data={"notify_email": "x@example.de"}).status_code == 403
assert admin.post("/settings/notify", data={"notify_email": "kaputt"}).status_code == 400
assert admin.post("/settings/notify", data={"notify_email": "werkstatt@example.de"}).headers["Location"].endswith("tab=meldungen")
assert 'value="werkstatt@example.de"' in admin.get("/settings?tab=meldungen").data.decode()
ben.post("/orders", data=order)
m = sent[-1]
assert len(sent) == 3 and m["To"] == "werkstatt@example.de" and "ben" in m["Subject"] and "Haken" in m["Subject"]
assert "/entry/" in m.get_body(("plain",)).get_content() and "PETG" in m.get_body(("html",)).get_content()
admin.post("/orders", data=order)
assert len(sent) == 3, "eigene Aufträge der Werkstatt lösen keine Mail aus"
# eigenes Bild beim Einreichen (Seite sperrt den Abruf): Bild landet am Auftrag, kaputte Datei wird still ignoriert
ben.post("/orders", data={**order, "image": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\0" * 20), "v.png")})
assert con.execute("SELECT image FROM links ORDER BY id DESC LIMIT 1").fetchone()[0].endswith(".png"), "eigenes Bild gespeichert"
ben.post("/orders", data={**order, "image": (io.BytesIO(b"kein bild"), "x.png")})
assert con.execute("SELECT image FROM links ORDER BY id DESC LIMIT 1").fetchone()[0] is None, "kaputtes Bild ignoriert"
# MakerWorld-Versuch (PR #28): aus = kein Abruf; an = Bild nachholen, Titel bleibt, jeder Auftrag nur einmal
from PIL import Image as _Im
_buf = io.BytesIO(); _Im.new("RGB", (4, 4), "red").save(_buf, "PNG")
_mw_calls = []
def _mw_preview(url, creds=None):
    _mw_calls.append((url, creds))
    return {"error": None, "title": "Car Clip", "site": "MakerWorld", "image": (_buf.getvalue(), "png")}
_held, A.preview = A.preview, _mw_preview
with A.db() as _dbc:
    _dbc.execute("INSERT INTO links (title, url) VALUES ('Parkticket', 'https://makerworld.com/models/2562044?x=1')")
    _lid = _dbc.execute("SELECT last_insert_rowid()").fetchone()[0]
    assert A.makerworld_missing(_dbc) == [], "ausgeschaltet: nichts nachholen"
    A.put_setting(_dbc, "makerworld_api", "1")
    _rows = A.makerworld_missing(_dbc)
assert [r[0] for r in _rows] == [_lid], _rows
A.fill_makerworld_images(_rows)
with A.db() as _dbc:
    _row = _dbc.execute("SELECT title, site, image FROM links WHERE id = ?", (_lid,)).fetchone()
    assert A.makerworld_missing(_dbc) == [], "schon versucht"
    A.put_setting(_dbc, "makerworld_api", "")
assert _mw_calls == [("https://makerworld.com/models/2562044?x=1", {"makerworld": True})], _mw_calls
assert _row["title"] == "Parkticket" and _row["site"] == "MakerWorld" and _row["image"].endswith(".webp"), tuple(_row)
A.preview = _held
assert ben.post("/settings/previews", data={"makerworld_api": "1"}).status_code == 403
# Zugänge für Link-Vorschauen: nur Werkstatt, verschlüsselt gespeichert, nie wieder angezeigt, .env hat Vorrang
assert ben.post("/settings/previews", data={"THINGIVERSE_TOKEN": "x"}).status_code == 403
admin.post("/settings/previews", data={"THINGIVERSE_TOKEN": " tok-123 ", "CULTS3D_USER": "nick", "CULTS3D_KEY": "key-456"})
raw = con.execute("SELECT value FROM settings WHERE key = 'secret:THINGIVERSE_TOKEN'").fetchone()[0]
assert raw and "tok-123" not in raw, "nur verschlüsselt in der Datenbank"
assert A.secret_state(con, "THINGIVERSE_TOKEN") == ("tok-123", "db")
page = admin.get("/settings?tab=verbindungen").data.decode()
assert "tok-123" not in page and "key-456" not in page and "✓ gesetzt" in page, "wird nie wieder angezeigt"
ben.post("/orders", data=order)
assert seen_creds[-1] == {"THINGIVERSE_TOKEN": "tok-123", "CULTS3D_USER": "nick", "CULTS3D_KEY": "key-456", "makerworld": False}, "Zugänge gehen an die Vorschau"
admin.post("/settings/previews", data={"THINGIVERSE_TOKEN": "", "CULTS3D_KEY": "neu-789"})
assert A.secret_state(con, "THINGIVERSE_TOKEN")[0] == "tok-123", "leeres Feld lässt den Wert unverändert"
assert A.secret_state(con, "CULTS3D_KEY")[0] == "neu-789"
os.environ["CULTS3D_USER"] = "aus-env"
assert A.secret_state(con, "CULTS3D_USER") == ("aus-env", "env"), ".env hat Vorrang"
del os.environ["CULTS3D_USER"]
con.execute("UPDATE settings SET value = 'kaputt' WHERE key = 'secret:CULTS3D_KEY'"); con.commit()
assert A.secret_state(con, "CULTS3D_KEY") == ("", "broken"), "unlesbar (SECRET_KEY geändert) → leer statt Absturz"
admin.post("/settings/previews", data={"clear_THINGIVERSE_TOKEN": "1", "clear_CULTS3D_KEY": "1", "clear_CULTS3D_USER": "1"})
assert A.preview_creds(con) == {"THINGIVERSE_TOKEN": "", "CULTS3D_USER": "", "CULTS3D_KEY": "", "makerworld": False}, "Entfernen löscht"
sent.pop(), sent.pop()   # die zwei Test-Werkstatt-Mails zählen nicht für die folgenden Zähler
# Rückfragen: Freund → Mail an die Werkstatt, Werkstatt → Mail an den Freund; fremde Aufträge tabu
k_id = con.execute("SELECT MAX(id) FROM links WHERE user_id = (SELECT id FROM users WHERE name = 'ben')").fetchone()[0]
assert anna.post(f"/entry/{k_id}/comment", data={"text": "fremd"}).status_code in (403, 404), "anna ist hier gesperrt"
assert ben.post(f"/entry/{k_id}/comment", data={"text": "Geht das <b>in Schwarz</b>?"}).status_code == 302
assert sent[-1]["To"] == "werkstatt@example.de" and "Kommentar" in sent[-1]["Subject"]
assert "in Schwarz" in sent[-1].get_body(("plain",)).get_content()
ben.post("/me", data={"email": "ben@example.org"})
admin.post(f"/entry/{k_id}/comment", data={"text": "Klar!"})
assert sent[-1]["To"] == "ben@example.org" and "Klar!" in sent[-1].get_body(("html",)).get_content()
page = ben.get(f"/entry/{k_id}").data.decode()
assert "&lt;b&gt;in Schwarz" in page and "Klar!" in page, "Kommentare sichtbar und escaped"
n = len(sent)
ben.post(f"/entry/{k_id}/comment", data={"text": "   "})
assert len(sent) == n and con.execute("SELECT COUNT(*) FROM comments WHERE link_id = ?", (k_id,)).fetchone()[0] == 2
# Interne Notiz: nur Werkstatt
assert ben.post(f"/entry/{k_id}/note", data={"note": "x"}).status_code == 403
admin.post(f"/entry/{k_id}/note", data={"note": "Platte 2"})
assert "Platte 2" in admin.get(f"/entry/{k_id}").data.decode() and "Platte 2" not in ben.get(f"/entry/{k_id}").data.decode()
# Mails pausieren: Adresse bleibt, aber nichts geht raus (beide Seiten)
ben.post("/me", data={"email": "ben@example.org", "mute": "1"})
admin.post("/settings/notify", data={"notify_email": "werkstatt@example.de", "mute": "1"})
n = len(sent)
admin.post(f"/entry/{k_id}/comment", data={"text": "Still?"})
admin.post(f"/entry/{k_id}/status", data={"status": "geplant"})
ben.post(f"/entry/{k_id}/comment", data={"text": "Ja"})
assert len(sent) == n, "pausiert → keine Mails"
assert 'name="mute" value="1" checked' in ben.get("/me").data.decode()
assert 'name="mute" value="1" checked' in admin.get("/settings?tab=meldungen").data.decode()
assert con.execute("SELECT email FROM users WHERE name = 'ben'").fetchone()[0] == "ben@example.org"
ben.post("/me", data={"email": "ben@example.org"})
admin.post(f"/entry/{k_id}/comment", data={"text": "Wieder da"})
assert len(sent) == n + 1, "ohne Haken wieder Mails"
# Platz in der Warteschlange: Geplantes zuerst, dann Neues der Reihe nach; erledigt → kein Platz
import re  # noqa: E402
def place(c, i):
    m = re.search(r"Platz (\d+) in der Warteschlange", c.get(f"/entry/{i}").data.decode())
    return int(m.group(1)) if m else None
r = ben.post("/orders", data={"model": (io.BytesIO(CUBE), "nochmal.stl"), "choice": f"r:{pid}",
                              "requestor_note": "Bitte genau so noch einmal."},
             content_type="multipart/form-data")
q1 = int(r.headers["Location"].rsplit("/", 1)[1])
open_ = con.execute("SELECT COUNT(*) FROM links WHERE status IN ('neu', 'geplant') AND COALESCE(archived, '') = ''").fetchone()[0]
assert place(ben, q1) == open_, "neuester Auftrag steht hinten"
assert place(ben, k_id) < place(ben, q1)
admin.post(f"/entry/{q1}/status", data={"status": "geplant"})
assert place(ben, q1) <= con.execute("SELECT COUNT(*) FROM links WHERE status = 'geplant' AND COALESCE(archived, '') = ''").fetchone()[0]
# Foto vom fertigen Druck: nur Werkstatt lädt hoch, Freund sieht es und bekommt es mit der Gedruckt-Mail
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20
assert ben.post(f"/entry/{q1}/photo", data={"photo": (io.BytesIO(PNG), "f.png")}, content_type="multipart/form-data").status_code == 403
assert admin.post(f"/entry/{q1}/photo", data={"photo": (io.BytesIO(b"kein bild"), "f.png")}, content_type="multipart/form-data").status_code == 400
admin.post(f"/entry/{q1}/photo", data={"photo": (io.BytesIO(PNG), "f.png")}, content_type="multipart/form-data")
photo = con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0]
assert photo and ben.get(f"/img/{photo}").data == PNG and anon.get(f"/img/{photo}").status_code == 403
admin.post(f"/entry/{q1}/photo", data={"photo": (io.BytesIO(PNG), "g.png")}, content_type="multipart/form-data")
assert not os.path.exists(os.path.join(A.IMAGES, photo)), "altes Foto wird ersetzt, nicht liegen gelassen"
# Vorschaubild ersetzen nimmt das Foto vom fertigen Druck mit (nur Formular der Werkstatt, nicht das Auto-Vorschaubild)
photo = con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0]
assert 'name="also_photo" value="1" checked' in admin.get(f"/entry/{q1}").data.decode()
assert 'name="also_photo" value="1" checked' not in ben.get(f"/entry/{q1}").data.decode()
admin.post(f"/links/{q1}/image", data={"image": (io.BytesIO(PNG), "a.png")}, content_type="multipart/form-data")
assert con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0] == photo, "Auto-Vorschaubild lässt das Foto"
ben.post(f"/links/{q1}/image", data={"image": (io.BytesIO(PNG), "b.png"), "also_photo": "1"}, content_type="multipart/form-data")
assert con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0] == photo, "Freund ersetzt das Foto nicht"
NEW = PNG[:8] + bytes([2]) * 20
admin.post(f"/links/{q1}/image", data={"image": (io.BytesIO(NEW), "c.png"), "also_photo": "1"}, content_type="multipart/form-data")
photo2 = con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0]
assert photo2 != photo and not os.path.exists(os.path.join(A.IMAGES, photo)) and ben.get(f"/img/{photo2}").data == NEW
# Auftragsliste lädt das Skript für das vergrößerte Vorschaubild
assert "zoom.js" in ben.get("/").data.decode()
# Das Foto reserviert seinen Platz: width/height wie im Browser gedreht (EXIF), ohne lesbares Bild ohne Angabe
assert 'alt="Foto vom fertigen Druck"' in ben.get(f"/entry/{q1}").data.decode()
assert 'width=' not in ben.get(f"/entry/{q1}").data.decode().split('alt="Foto vom fertigen Druck"')[0].rsplit("<img", 1)[1]
from PIL import Image  # noqa: E402
for fmt, turn, size in (("JPEG", 6, 'width="30" height="40"'), ("PNG", None, 'width="40" height="30"')):
    buf, exif = io.BytesIO(), Image.Exif()
    if turn:
        exif[0x0112] = turn
    Image.new("RGB", (40, 30)).save(buf, fmt, exif=exif)
    buf.seek(0)
    admin.post(f"/entry/{q1}/photo", data={"photo": (buf, "f." + fmt.lower())}, content_type="multipart/form-data")
    assert size in ben.get(f"/entry/{q1}").data.decode(), (fmt, size)
# Vorschaubild ersetzen nimmt das Foto vom fertigen Druck mit (nur Formular der Werkstatt, nicht das Auto-Vorschaubild)
photo = con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0]
assert 'name="also_photo" value="1" checked' in admin.get(f"/entry/{q1}").data.decode()
assert 'name="also_photo" value="1" checked' not in ben.get(f"/entry/{q1}").data.decode()
admin.post(f"/links/{q1}/image", data={"image": (io.BytesIO(PNG), "a.png")}, content_type="multipart/form-data")
assert con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0] == photo, "Auto-Vorschaubild lässt das Foto"
ben.post(f"/links/{q1}/image", data={"image": (io.BytesIO(PNG), "b.png"), "also_photo": "1"}, content_type="multipart/form-data")
assert con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0] == photo, "Freund ersetzt das Foto nicht"
NEW = PNG[:8] + bytes([2]) * 20
admin.post(f"/links/{q1}/image", data={"image": (io.BytesIO(NEW), "c.png"), "also_photo": "1"}, content_type="multipart/form-data")
photo2 = con.execute("SELECT photo FROM links WHERE id = ?", (q1,)).fetchone()[0]
assert photo2 != photo and not os.path.exists(os.path.join(A.IMAGES, photo)) and ben.get(f"/img/{photo2}").data == NEW
assert place(ben, q1) is not None and 'Nochmal drucken' not in ben.get(f"/entry/{q1}").data.decode()
admin.post(f"/entry/{q1}/status", data={"status": "gedruckt"})
att = [p for p in sent[-1].iter_attachments()]
assert len(att) == 1 and att[0].get_content_type() == "image/png", "Foto hängt an der Gedruckt-Mail"
assert place(ben, q1) is None
# Nochmal drucken: nur eigener, gedruckter Auftrag; Datei wird kopiert (nicht verschoben)
assert admin.post(f"/entry/{q1}/repeat", data={"qty": "1"}).status_code == 400, "nicht der Besitzer"
assert ben.post(f"/entry/{k_id}/repeat", data={"qty": "1"}).status_code == 400, "noch nicht gedruckt"
r = ben.post(f"/entry/{q1}/repeat", data={"qty": "2"})
q2 = int(r.headers["Location"].rsplit("/", 1)[1])
old, new = (A.db().execute("SELECT * FROM links WHERE id = ?", (i,)).fetchone() for i in (q1, q2))
assert new["status"] == "neu" and new["qty"] == 2 and new["title"] == old["title"] and new["file"] != old["file"]
assert all(os.path.exists(os.path.join(A.MODELS, x["file"])) for x in (old, new))
assert ben.get(f"/models/{q2}/file").data == CUBE and new["filament"] == old["filament"]
assert new["requestor_note"] == old["requestor_note"] == "Bitte genau so noch einmal."
ben.post("/me", data={"email": ""})
admin.post("/settings/notify", data={"notify_email": ""})
# --- Push-Nachricht an die Werkstatt über ntfy ------------------------------
import base64  # noqa: E402
import json  # noqa: E402
assert A.ntfy.split("https://ntfy.example.org/druck") == ("https://ntfy.example.org/", "druck")
assert A.ntfy.split("http://192.168.1.5:8081/ntfy/werk_statt/") == ("http://192.168.1.5:8081/ntfy/", "werk_statt"), "Heimnetz und Unterpfad"
for bad in ("ftp://x.org/a", "https://x.org/", "https://x.org/a b", "https://u:p@x.org/a", "https://x.org/a?x=1", "https://x.org:99999/a", "druck"):
    assert A.ntfy.split(bad) is None, bad
req = A.ntfy.request("https://ntfy.example.org/druck", "tk_abc", {"title": "Größer 🖨"})
assert req.full_url == "https://ntfy.example.org/" and req.get_header("Authorization") == "Bearer tk_abc"
assert json.loads(req.data) == {"topic": "druck", "title": "Größer 🖨"}, "JSON an die Server-Adresse, Umlaute kein Problem"
# Base64 nicht fest ins Repo, sonst derselbe Scanner-Treffer wie beim Cults3D-Test.
ntfy_pw = "ich:geheim"
assert A.ntfy.request("https://n.org/a", ntfy_pw, {}).get_header("Authorization") == "Basic " + base64.b64encode(ntfy_pw.encode()).decode()
assert A.ntfy.request("https://n.org/a", "", {}).get_header("Authorization") is None
assert A.ntfy.send_now("kaputt", "", {}) == "invalid url"
assert A.ntfy._NoRedirect().redirect_request() is None, "keine Weiterleitung (Token bleibt beim eingetragenen Server)"
pushed = []
A.ntfy.send = lambda url, tok, msg: pushed.append((url, tok, msg))
ntfy_answer = [None]
A.ntfy.send_now = lambda url, tok, msg: pushed.append((url, tok, msg)) or ntfy_answer[0]
upload = lambda: {"model": (io.BytesIO(CUBE), "push.stl"), "choice": f"r:{pid}", "qty": "2"}
ben.post("/orders", data=upload(), content_type="multipart/form-data")
assert not pushed, "ohne Thema keine Push-Nachricht"
assert ben.post("/settings/ntfy", data={"ntfy_url": "https://ntfy.example.org/druck"}).status_code == 403
assert ben.post("/settings/ntfy/test").status_code == 403
assert admin.post("/settings/ntfy/test").status_code == 400, "Test ohne Thema geht nicht"
assert admin.post("/settings/ntfy", data={"ntfy_url": "https://ntfy.example.org/"}).status_code == 400
r = admin.post("/settings/ntfy", data={"ntfy_url": " https://ntfy.example.org/druck ", "ntfy_token": "tk_geheim"})
assert r.headers["Location"].endswith("tab=meldungen#ntfy")
raw = con.execute("SELECT value FROM settings WHERE key = 'secret:NTFY_TOKEN'").fetchone()[0]
assert raw and "tk_geheim" not in raw, "Zugang nur verschlüsselt in der Datenbank"
page = admin.get("/settings?tab=meldungen").data.decode()
assert 'value="https://ntfy.example.org/druck"' in page and "tk_geheim" not in page and "Testnachricht senden" in page
ben.post("/orders", data=upload(), content_type="multipart/form-data")
url, tok, msg = pushed[-1]
assert (url, tok) == ("https://ntfy.example.org/druck", "tk_geheim") and len(pushed) == 1
assert msg["title"] == "Neuer Druckwunsch von ben" and "push" in msg["message"] and "Stückzahl: 2" in msg["message"]
assert msg["click"].endswith(f"/entry/{con.execute('SELECT MAX(id) FROM links').fetchone()[0]}") and msg["tags"] == ["printer"]
admin.post("/orders", data=upload(), content_type="multipart/form-data")
assert len(pushed) == 1, "eigene Aufträge der Werkstatt lösen keine Push-Nachricht aus"
ben.post(f"/entry/{k_id}/comment", data={"text": "Geht auch Rot?"})
assert pushed[-1][2]["title"] == "Neuer Kommentar von ben" and "Geht auch Rot?" in pushed[-1][2]["message"]
assert pushed[-1][2]["tags"] == ["speech_balloon"] and len(pushed) == 2
admin.post(f"/entry/{k_id}/comment", data={"text": "Ja"})
assert len(pushed) == 2, "Antwort der Werkstatt geht nicht an die Werkstatt"
en = client(); login(en, "admin", "adminpw"); en.post("/lang", data={"lang": "en"})
en.post("/settings/ntfy", data={"ntfy_url": "https://ntfy.example.org/druck"})
ben.post(f"/entry/{k_id}/comment", data={"text": "Danke"})
assert pushed[-1][2]["title"] == "New comment from ben", "Sprache wie beim Einrichten"
assert pushed[-1][1] == "tk_geheim", "leeres Feld lässt den Zugang unverändert"
assert "Danke" in pushed[-1][2]["message"] and "tk_geheim" not in str(pushed[-1][2])
# Testnachricht: sofort, Ergebnis steht direkt in der Karte
r = admin.post("/settings/ntfy/test")
assert r.status_code == 200 and "Testnachricht ist raus." in r.data.decode() and pushed[-1][2]["title"] == "Testnachricht von PleasePrintit"
ntfy_answer[0] = "HTTP Error 403: Forbidden"
r = admin.post("/settings/ntfy/test")
assert r.status_code == 502 and "HTTP Error 403: Forbidden" in r.data.decode()
# Pausieren und Entfernen
n = len(pushed)
admin.post("/settings/ntfy", data={"ntfy_url": "https://ntfy.example.org/druck", "mute": "1", "clear_token": "1"})
ben.post(f"/entry/{k_id}/comment", data={"text": "Still"})
assert len(pushed) == n, "pausiert → keine Push-Nachricht"
assert A.secret_state(con, "NTFY_TOKEN") == ("", "") and 'name="mute" value="1" checked' in admin.get("/settings?tab=meldungen").data.decode()
os.environ["NTFY_TOKEN"] = "aus-env"
admin.post("/settings/ntfy", data={"ntfy_url": "https://ntfy.example.org/druck"})
ben.post(f"/entry/{k_id}/comment", data={"text": "Laut"})
assert pushed[-1][1] == "aus-env", ".env hat Vorrang"
assert "(in der .env gesetzt, dort ändern)" in admin.get("/settings?tab=meldungen").data.decode()
del os.environ["NTFY_TOKEN"]
admin.post("/settings/ntfy", data={"ntfy_url": ""})
n = len(pushed)
ben.post(f"/entry/{k_id}/comment", data={"text": "Weg"})
assert len(pushed) == n, "leeres Thema → aus"
A.preview = real_preview
del os.environ["SMTP_HOST"]
# --- Stückzahl und Neu-Einreichen mit anderem Filament ----------------------
admin.post("/settings/bed", data={"bed_x": "", "bed_y": "", "bed_z": ""})
r = ben.post("/orders", data={"model": (io.BytesIO(CUBE), "drei.stl"), "choice": f"r:{pid}", "qty": "3",
                              "requestor_note": "Hinweis beim Neu-Einreichen"},
             content_type="multipart/form-data")
q_id = int(r.headers["Location"].rsplit("/", 1)[1])
page = ben.get(f"/entry/{q_id}").data.decode()
assert "3 Stück" in page and "≈ 4 g" in page and "0,08 €" in page, "3 × 1,27 g × 20 €/kg"
for bad, want in (("0", 1), ("999", A.MAX_QTY), ("abc", 1)):
    r = ben.post("/orders", data={"url": "http://127.0.0.1/q", "choice": f"r:{pid}", "qty": bad})
    assert con.execute("SELECT qty FROM links ORDER BY id DESC").fetchone()[0] == want, bad

f_before = set(os.listdir(A.MODELS))
assert ben.post(f"/entry/{q_id}/resubmit", data={"choice": f"r:{pid}"}).status_code == 400, "nur bei Filament-Grund"
admin.post(f"/entry/{q_id}/status?status=abgelehnt", data={"reason": "Filament nicht vorrätig"})
page = ben.get(f"/entry/{q_id}").get_data(as_text=True)
assert "Mit anderem Filament neu einreichen" in page
assert f'action="/entry/{q_id}/requestor_note"' in page and "Hinweis beim Neu-Einreichen</textarea>" in page
assert ben.post(f"/entry/{q_id}/requestor_note", data={"requestor_note": "Neuer Hinweis"}).status_code == 302
assert "Neuer Hinweis</textarea>" in ben.get(f"/entry/{q_id}").get_data(as_text=True)
assert anna.post(f"/entry/{q_id}/resubmit", data={"choice": f"r:{pid}"}).status_code in (403, 404), "fremd"
assert ben.post(f"/entry/{q_id}/resubmit", data={"choice": "c:999"}).status_code == 400
r = ben.post(f"/entry/{q_id}/resubmit", data={"choice": f"r:{pid}", "qty": "2"})
n_id = int(r.headers["Location"].rsplit("/", 1)[1])
old, new = (con.execute("SELECT * FROM links WHERE id = ?", (i,)).fetchone() for i in (q_id, n_id))
assert n_id > q_id and new[0] == n_id
row = lambda i: dict(zip([c[1] for c in con.execute("PRAGMA table_info(links)")], con.execute("SELECT * FROM links WHERE id = ?", (i,)).fetchone()))  # noqa: E731
o, n = row(q_id), row(n_id)
assert o["successor"] == n_id and o["file"] is None and o["size"] == 0
assert n["file"] and n["status"] == "neu" and n["qty"] == 2 and n["user_id"] == o["user_id"] and n["volume"] == o["volume"]
assert n["requestor_note"] == "Neuer Hinweis"
with A.db() as c2:
    logged = [tuple(r) for r in c2.execute("SELECT link_id, user_id, old, new FROM note_log WHERE link_id IN (?, ?)", (q_id, n_id))]
assert logged == [(n_id, o["user_id"], "Hinweis beim Neu-Einreichen", "Neuer Hinweis")], "Verlauf zieht mit um"
assert set(os.listdir(A.MODELS)) == f_before, "Datei verschoben, nicht kopiert"
assert ben.get(f"/models/{n_id}/file").status_code == 200
assert ben.post(f"/entry/{q_id}/resubmit", data={"choice": f"r:{pid}"}).status_code == 400, "nur einmal"
assert f"#{n_id:04d}" in ben.get(f"/entry/{q_id}").data.decode()
assert "Neuer Hinweis</textarea>" in ben.get(f"/entry/{q_id}").get_data(as_text=True)
# --- Impressum / Datenschutz: öffentlich lesbar, nur Werkstatt schreibt, Impressum verschleiert ---
import base64, json  # noqa: E401,E402
anon = client()
assert anon.get("/impressum").status_code == 200 and anon.get("/datenschutz").status_code == 200
assert anon.get("/agb").status_code in (403, 404)
assert 'href="/impressum"' in anon.get("/").data.decode(), "Link auf der Anmeldeseite"
assert 'name="robots" content="noindex' in anon.get("/").data.decode()
assert "Disallow: /" in anon.get("/robots.txt").data.decode()
assert ben.post("/settings/legal", data={"imp_name": "x"}).status_code == 403
assert admin.post("/settings/legal", data={"imp_name": "Max Muster", "imp_email": "kaputt"}).status_code == 400
admin.post("/settings/legal", data={"imp_name": "Max Muster", "imp_street": "Musterweg 1", "imp_city": "12345 Musterstadt",
                                    "imp_email": "max@example.de", "imp_phone": "",
                                    "datenschutz": A.DATENSCHUTZ_TEMPLATE})
page = anon.get("/impressum").data.decode()
for secret in ("Max Muster", "Musterweg", "max@example.de", "@example"):
    assert secret not in page, f"{secret} steht lesbar im HTML"
blob = page.split('data-blob="')[1].split('"')[0]
assert json.loads(base64.b64decode(blob[::-1]))["imp_name"] == "Max Muster", "Browser kann es zusammensetzen"
assert A.text_setting(sqlite3.connect(A.DB), "datenschutz") == "", "unveränderte Vorlage wird nicht veröffentlicht"
admin.post("/settings/legal", data={"imp_name": "Max Muster", "datenschutz": "Eigener Text <b>"})
assert "Eigener Text &lt;b&gt;" in anon.get("/datenschutz").data.decode()
assert "Meldungen über" not in anon.get("/datenschutz").data.decode(), "ohne ntfy/Apprise kein Zusatz"
admin.post("/settings/ntfy", data={"ntfy_friends": "https://ntfy.example.org"})
_ds = anon.get("/datenschutz").data.decode()
assert "Meldungen über ntfy" in _ds and (srv := A.friends_server()) and srv in _ds and "Meldungen über Apprise" not in _ds
anon.set_cookie("lang", "en"); assert "Notifications through ntfy" in anon.get("/datenschutz").data.decode(); anon.delete_cookie("lang")
admin.post("/settings/ntfy", data={"ntfy_friends": ""})
assert "Meldungen über" not in anon.get("/datenschutz").data.decode(), "Zusatz verschwindet wieder"
assert 'href="/datenschutz"' in admin.get("/new").data.decode(), "Link in der Fußzeile"
# --- Kurze Einladungscodes ----------------------------------------------------
A.FAILS.clear()
admin.post("/users/invite")
t = token()
assert len(t) == A.INVITE_LEN and set(t) <= set(A.INVITE_ALPHABET), t
assert client().get(f"/invite/{t.upper()}").status_code == 200, "Groß/Klein egal"
A.FAILS.clear()
guess = client()
for _ in range(A.MAX_FAILS):
    assert guess.get("/invite/zzzzz").status_code == 404
assert guess.get(f"/invite/{t}").status_code == 429, "Raten wird gebremst"
A.FAILS.clear()
# --- Passwort vergessen ------------------------------------------------------
A.FAILS.clear()
assert 'href="/forgot"' in client().get("/").data.decode()
assert client().get("/forgot").status_code == 200
uid = con.execute("SELECT id FROM users WHERE name = 'ben'").fetchone()[0]
con.execute("UPDATE users SET email = 'ben@example.org' WHERE id = ?", (uid,)); con.commit()
os.environ["SMTP_HOST"] = "smtp.example.org"
sent.clear()
# ohne PUBLIC_URL keine Reset-Mail: sonst bestimmt der Host-Header, wohin der Link zeigt
with patch.object(A, "PUBLIC_URL", ""):
    assert client().post("/forgot", data={"who": "ben"}, headers={"Host": "boese.example"}).status_code == 200
assert not sent and not con.execute("SELECT 1 FROM resets").fetchone()
public_url = patch.object(A, "PUBLIC_URL", "https://druck.example.org")
public_url.start()
same = {client().post("/forgot", data={"who": w}).data.decode().count("ok-msg") for w in ("ben", "niemand", "anna")}
assert same == {1}, "gleiche Antwort, egal ob es das Konto gibt"
assert len(sent) == 1 and sent[0]["To"] == "ben@example.org", "nur Ben (aktiv + Adresse) bekommt Mail"
link = sent[0].get_body(("plain",)).get_content().split("/reset/")[1].split()[0]
assert len(link) == A.INVITE_LEN
assert "https://druck.example.org/reset/" in sent[0].get_body(("plain",)).get_content()
public_url.stop()
r = client().get(f"/reset/{link}"); assert r.status_code == 200 and "ben" in r.data.decode()
assert client().post(f"/reset/{link}", data={"password": "kurz"}).status_code == 400
fresh = client()
assert fresh.post(f"/reset/{link}", data={"password": "neuespasswort"}).status_code == 302
assert fresh.get("/me").status_code == 200, "danach angemeldet"
assert login(client(), "ben", "neuespasswort").status_code == 302
assert client().get(f"/reset/{link}").status_code == 404, "Link nur einmal"
# Werkstatt erzeugt Link für Freund ohne Mail
A.FAILS.clear()
assert ben.post(f"/users/{uid}/reset").status_code == 403
admin.post(f"/users/{uid}/reset")
assert "/reset/" in admin.get("/users").data.decode()
tok = con.execute("SELECT token FROM resets WHERE used = 0").fetchone()[0]
con.execute("UPDATE resets SET created = datetime('now', '-25 hours') WHERE token = ?", (tok,)); con.commit()
assert client().get(f"/reset/{tok}").status_code == 404, "nach 24 Stunden abgelaufen"
del os.environ["SMTP_HOST"]
A.FAILS.clear()
benpw = "neuespasswort"
assert login(ben, "ben", benpw).status_code == 302

# Archiv: Erledigtes wandert nach der Frist aus der Warteschlange; Suche, Zeitraum, Knöpfe
r = admin.post("/orders", data={"url": "http://127.0.0.1/archiv", "title": "Archivstueck", "choice": f"r:{pid}"})
aid = int(r.headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{aid}/status", data={"status": "gedruckt"})
assert "Archivstueck" in admin.get("/").data.decode(), "frisch gedruckt: noch in der Warteschlange"
old = lambda: (con.execute("UPDATE status_log SET at = '01.01.2020 10:00' WHERE link_id = ?", (aid,)), con.commit())
old()
assert "Archivstueck" not in admin.get("/").data.decode(), "nach 14 Tagen archiviert"
assert "Archivstueck" in admin.get("/?archiv=1&q=archivst").data.decode()
assert "Archivstueck" not in admin.get("/?archiv=1&bis=2000-01-01").data.decode(), "Zeitraum filtert"
assert anna.post("/archive", data={"id": aid, "action": "restore"}).status_code == 403
admin.post("/archive", data={"id": aid, "action": "restore"})
assert "Archivstueck" in admin.get("/").data.decode(), "zurückgeholt bleibt in der Warteschlange"
admin.post("/archive", data={"id": [str(aid), str(anna_id)], "action": "archive"})
assert "Archivstueck" not in admin.get("/").data.decode(), "mehrere auf einmal"
assert "teil.stl" in admin.get("/?archiv=1&q=anna").data.decode(), "Suche nach Freund"
admin.post(f"/users/{anna_uid}/toggle")   # oben gesperrt, kurz wieder freischalten
login(anna, "anna", "annapasswort")
assert "teil.stl" in anna.get("/").data.decode(), "Freunde sehen ihre Aufträge weiter"
admin.post(f"/entry/{aid}/status", data={"status": "geplant"})
assert "Archivstueck" in admin.get("/").data.decode(), "Statuswechsel holt zurück"
admin.post("/settings/bed", data={"archive_days": "0"})
admin.post(f"/entry/{aid}/status", data={"status": "gedruckt"})
old()
assert "Archivstueck" in admin.get("/").data.decode(), "0 Tage = nie automatisch"
assert admin.get(f"/entry/{aid}").status_code == 200

# Werkstatt öffnet abgelehnten Auftrag mit Grund (Platzhalter {text} kollidierte mit _())
admin.post(f"/entry/{aid}/status?status=abgelehnt", data={"reason": "Zu komplex"})
assert "Der Freund liest" in admin.get(f"/entry/{aid}").data.decode()

# Statistik: Werkstatt sieht alles, Freunde nur ihre eigenen Zahlen
from datetime import datetime, timedelta  # noqa: E402
admin.post("/users/invite")
carl = client()
carl.post(f"/invite/{token()}", data={"name": "carl", "password": "carlpasswort"})
cid_ = int(carl.post("/orders", data={"url": "http://127.0.0.1/c1", "choice": f"r:{pid}", "qty": "2"})
           .headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{cid_}/status", data={"status": "gedruckt"})
stamp = lambda d: d.strftime("%d.%m.%Y %H:%M")
con.execute("UPDATE status_log SET at = ? WHERE link_id = ? AND status = 'neu'", (stamp(datetime.now() - timedelta(days=3)), cid_))
con.execute("UPDATE status_log SET at = ? WHERE link_id = ? AND status = 'gedruckt'", (stamp(datetime.now()), cid_))
con.commit()
carl_uid = con.execute("SELECT id FROM users WHERE name = 'carl'").fetchone()[0]
with A.app.test_request_context("/"):
    with A.db() as db_:
        st = A.stats(db_, carl_uid)
        assert st["total"]["orders"] == 1 and st["total"]["pieces"] == 2
        assert round(st["wait"], 1) == 3.0 and st["filaments"] == [("PETG", 1)]
        assert sum(p["in"] for _l, p in st["months"]) == 1 and st["months"][-1][1]["out"] == 1
        assert st["months"][-1][0] == datetime.now().strftime("%m/%Y"), "neuester Monat zuletzt"
        assert len(st["months"]) == 1 and st["years"] == [], "leere Monate fehlen"
        db_.execute("UPDATE links SET created = '05.03.2020 10:00' WHERE id = ?", (cid_,))
        db_.execute("DELETE FROM status_log WHERE link_id = ? AND status = 'neu'", (cid_,))
        alt = A.stats(db_, carl_uid)
        assert alt["years"][0][0] == 2020 and alt["years"][0][1]["in"] == 1, "frühere Jahre als Summe"
        assert [p["in"] for _l, p in alt["months"]] == [0], "Gedruckt zählt im laufenden Jahr"
        db_.rollback()
        alle = A.stats(db_)
        assert alle["total"]["orders"] == db_.execute("SELECT COUNT(*) FROM links").fetchone()[0]
        assert ("Zu komplex", 1) in alle["reasons"]
assert carl.get("/stats").status_code == 403
assert "3,0 Tage" in carl.get("/me").data.decode()
page = admin.get("/stats").data.decode()
assert "Ablehnungsgründe" in page and "PETG" in page

# Trinkgeld: nur https-Links, nur die Werkstatt stellt ein; Knopf bei gedruckt und im Profil
TIP = "https://paypal.me/werkstatt"
assert "Trinkgeld geben" not in carl.get("/me").data.decode(), "ohne Link kein Knopf"
assert carl.post("/settings/tip", data={"tip_url": TIP}).status_code == 403
for bad in ("javascript:alert(1)", "http://paypal.me/x", "https://localhost", "https://a@paypal.me/x", "paypal.me/x"):
    assert admin.post("/settings/tip", data={"tip_url": bad}).status_code == 400, bad
assert admin.post("/settings/tip", data={"tip_url": TIP}).status_code == 302
assert f'href="{TIP}"' in carl.get("/me").data.decode()
assert f'href="{TIP}"' in carl.get(f"/entry/{cid_}").data.decode(), "bei gedrucktem Auftrag"
carl.post("/orders", data={"url": "http://127.0.0.1/c2", "choice": f"r:{pid}"})
offen = con.execute("SELECT MAX(id) FROM links WHERE user_id = ?", (carl_uid,)).fetchone()[0]
assert "Trinkgeld geben" not in carl.get(f"/entry/{offen}").data.decode(), "nicht bei offenem Auftrag"
assert "Trinkgeld geben" not in admin.get(f"/entry/{cid_}").data.decode(), "Werkstatt sieht keinen Knopf"
admin.post("/settings/tip", data={"tip_url": ""})
assert "Trinkgeld geben" not in carl.get("/me").data.decode(), "geleert = weg"

# STEP: Upload wird am Inhalt erkannt; Volumen reicht die Auftragsseite einmalig und plausibel nach
STEP = b"ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"
assert carl.post("/orders", data={"model": (io.BytesIO(b"kein step"), "fake.step"), "choice": f"r:{pid}"},
                 content_type="multipart/form-data").status_code == 400
r = carl.post("/orders", data={"model": (io.BytesIO(STEP), "Halter.STEP"), "choice": f"r:{pid}", "dims_x": "10",
                               "dims_y": "10", "dims_z": "10"}, content_type="multipart/form-data")
sid = int(r.headers["Location"].rsplit("/", 1)[1])
page = carl.get(f"/entry/{sid}").data.decode()
assert 'data-kind="step"' in page and f'data-measure="/entry/{sid}/measure?part=' in page
assert carl.get(f"/models/{sid}/file").data == STEP
admin.post("/settings/bed", data={"bed_x": "100", "bed_y": "100", "bed_z": "100"})
assert anna.post(f"/entry/{sid}/measure", data={"volume": "1"}).status_code == 404, "fremder Auftrag"
for bad in ("", "abc", "0", "-5", "nan", "inf", "1000.1"):   # Druckbett 1000 cm³
    assert carl.post(f"/entry/{sid}/measure", data={"volume": bad}).status_code == 400, bad
assert carl.post(f"/entry/{sid}/measure", data={"volume": "0.946"}).status_code == 204
assert carl.post(f"/entry/{sid}/measure", data={"volume": "5"}).status_code == 409, "nur einmal"
row = con.execute("SELECT volume, dims FROM links WHERE id = ?", (sid,)).fetchone()
assert row == (0.946, "10 × 10 × 10"), row
page = carl.get(f"/entry/{sid}").data.decode()
assert "data-measure=\"\"" in page and "0,9 cm³" in page, "danach Kostenschätzung statt erneuter Messung"
assert carl.post(f"/entry/{cid_}/measure", data={"volume": "1"}).status_code == 409, "nur für STEP"
assert "eval" not in carl.get(f"/entry/{sid}").headers["Content-Security-Policy"], "Seiten bleiben ohne eval"
csp = client().get("/static/occt/occt-import-js-worker.js").headers["Content-Security-Policy"]
assert "'unsafe-eval'" in csp and "'wasm-unsafe-eval'" in csp, "nur der STEP-Worker darf eval"
admin.post("/settings/bed", data={"bed_x": "", "bed_y": "", "bed_z": ""})

# Statische Dateien tragen ihren Stand in der Adresse, damit nach einem Update kein altes CSS aus dem Cache kommt
css = re.search(r'href="(/static/style\.css\?v=[0-9a-f]+)"', carl.get("/").data.decode())
assert css, "style.css mit ?v="
assert carl.get(css.group(1)).status_code == 200
with A.app.test_request_context():
    assert "?v=" not in A.url_for("static", filename="gibtsnicht.css"), "fehlende Datei ohne Version"
    # Ordner-Präfix der Importmap muss auf „/“ enden, sonst lädt die 3D-Vorschau nicht
    assert A.url_for("static", filename="three/addons/") == "/static/three/addons/", "Ordner ohne Version"

# Slicer-Knöpfe: nur gewählte, nur Werkstatt, Link mit Signatur holt genau die Datei ohne Anmeldung
assert "orcaslicer://" not in admin.get(f"/entry/{sid}").data.decode(), "ohne Auswahl keine Knöpfe"
assert carl.post("/settings/slicers", data={"slicer": "orca"}).status_code == 403
assert admin.post("/settings/slicers", data={"slicer": ["orca", "creality", "quatsch"]}).status_code == 302
assert con.execute("SELECT value FROM settings WHERE key = 'slicers'").fetchone()[0] == "orca,creality"
page = admin.get(f"/entry/{sid}").data.decode()
assert "In OrcaSlicer öffnen" in page and "crealityprintlink://open?file=" in page and "bambustudio://" not in page
assert "orcaslicer://" not in carl.get(f"/entry/{sid}").data.decode(), "Freunde sehen keine Slicer-Knöpfe"
from urllib.parse import unquote, urlparse  # noqa: E402
slicer_url = urlparse(unquote(page.split("orcaslicer://open?file=")[1].split('"')[0]))
assert slicer_url.path.endswith(f"/auftrag-{sid}.step"), slicer_url
assert anon.get(slicer_url.path).data == STEP, "Slicer braucht keine Anmeldung"
tok = slicer_url.path.split("/")[2]
assert anon.get(f"/slicer/{tok}x/a.stl").status_code == 403, "veränderter Link"
assert anon.get(f"/slicer/{A.slicer_signer.dumps(sid + 1000)}/a.stl").status_code == 404
real_max, A.SLICER_MAX_AGE = A.SLICER_MAX_AGE, -1
assert anon.get(slicer_url.path).status_code == 403, "abgelaufen"
A.SLICER_MAX_AGE = real_max
assert 'value="orca" checked' in admin.get("/settings?tab=verbindungen").data.decode()
admin.post("/settings/slicers", data={})

# Einstellungen in Tabs: jeder Tab zeigt nur seinen Bereich; Speichern führt in denselben Tab zurück
for tab, inside, outside in (("drucker", "bed_x", "tip_url"), ("filamente", "price_kg", "bed_x"),
                             ("werkstatt", "shop_name", "imp_name"), ("meldungen", "ntfy_url", "tip_url"),
                             ("verbindungen", "CULTS3D_KEY", "ntfy_url"), ("rechtliches", "imp_name", "price_kg"),
                             ("quatsch", "bed_x", "imp_name")):
    page = admin.get(f"/settings?tab={tab}").data.decode()
    assert f'name="{inside}"' in page and f'name="{outside}"' not in page, tab
for path, data, tab in (("/settings/bed", {"fill": "50"}, "drucker"), ("/settings/bed", {"archive_days": "14"}, "werkstatt"),
                        ("/settings/tip", {"tip_url": ""}, "werkstatt&sub=preise"), ("/settings/filaments", {"name": "ASA"}, "filamente"),
                        ("/settings/legal", {}, "rechtliches")):
    assert admin.post(path, data=data).headers["Location"].endswith(f"/settings?tab={tab}"), path
# Vorab zahlen: Haken pro Auftrag (order) und Guthaben-Konto (credit), pro Freund einschaltbar
admin.post(f"/settings/filaments/{pid}/price", data={"price_kg": "20", "density": "1.27"})
admin.post("/users/invite")
dora = client()
assert dora.post(f"/invite/{token()}", data={"name": "dora", "password": "dorapasswort"}).status_code == 302


def sql(q, *a):
    with sqlite3.connect(A.DB) as c:
        return c.execute(q, a).fetchall()


did = sql("SELECT id FROM users WHERE name = 'dora'")[0][0]


def pay_order(c, volume=100):
    """Neuer Auftrag; 100 cm³ PETG = 63,5 g = 1,27 € Filament, mit 30 % Aufschlag 1,65 €."""
    lid = int(c.post("/orders", data={"url": "http://127.0.0.1/pay", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
    sql("UPDATE links SET volume = ? WHERE id = ?", volume, lid)
    return lid


def status(lid, s):
    return admin.post(f"/entry/{lid}/status", data={"status": s}).status_code


def paid(lid):
    return sql("SELECT paid FROM links WHERE id = ?", lid)[0][0]


def bal():
    return round(sql("SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE user_id = ?", did)[0][0], 2)


o0 = pay_order(dora)
assert status(o0, "geplant") == 302 and status(o0, "gedruckt") == 302, "Modus aus: nichts ändert sich"
# Die Anzeige des Kostenanschlags ist unabhängig von der Vorauszahlung.
estimate_path = "/settings/cost-estimate"
assert dora.post(estimate_path, data={"cost_estimate": "full"}).status_code == 403
assert admin.post(estimate_path, data={"cost_estimate": "falsch"}).status_code == 400
assert admin.post("/settings/pay", data={"pay_mode": "", "pay_markup": "60"}).status_code == 302
entry_path = f"/entry/{o0}"


def request_list_price(client, path=entry_path):
    response = client.get("/")
    assert response.status_code == 200
    row = response.data.decode().split(f'href="{path}"', 1)[1].split("</a>", 1)[0]
    return row.split('<span class="price">', 1)[1].split("</span>", 1)[0]


page = dora.get(entry_path).data.decode()
assert 'Kosten (Schätzung)' in page and '<span class="big">1,27 €</span>' in page
assert request_list_price(dora) == "1,27 €"
assert admin.post(estimate_path, data={"cost_estimate": "full"}).status_code == 302
assert 'value="full" selected' in admin.get("/settings?tab=werkstatt&sub=preise").data.decode()
page = dora.get(entry_path).data.decode()
assert 'Kosten (Schätzung)' in page and '<span class="big">2,03 €</span>' in page
assert request_list_price(dora) == "2,03 €"
assert "inklusive Werkstattaufschlag" not in page
assert sql("SELECT price, paid FROM links WHERE id = ?", o0)[0] == (None, 0)
assert admin.post(estimate_path, data={"cost_estimate": "materials"}).status_code == 302
assert '<span class="big">1,27 €</span>' in dora.get(entry_path).data.decode()
# Erweitert: Zeit aus Gewicht und Druckrate, oder manuelle Zeit für den ganzen Auftrag.
duration_path = f"/entry/{o0}/print-time"
assert dora.post(duration_path, data={"print_time": "2:00"}).status_code == 403
assert admin.post(duration_path, data={"print_time": "2:60"}).status_code == 400
assert admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "falsch"}).status_code == 400
assert admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "advanced"}).status_code == 302
assert '<span class="big">1,98 €</span>' in dora.get(entry_path).data.decode()  # 20 % Filament, 30 % Maschine
rates = {"power_watts": "150", "energy_rate": "0,5", "labor_percent": "25", "labor_rate": "60"}
assert admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "advanced", **rates}).status_code == 302
assert "Für die Gesamtkosten fehlt noch die Druckzeit." in dora.get(entry_path).data.decode()
assert request_list_price(dora) == ""
assert admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "advanced",
                                     "print_rate": "31.75", **rates}).status_code == 302
page = admin.get(entry_path).data.decode()
assert '<span class="big">41,13 €</span>' in page and "2:00" in page
assert request_list_price(dora) == request_list_price(admin) == "41,13 €"
oversized = [pay_order(dora, volume=volume) for volume in (1e30, 1e308)]
assert request_list_price(dora) == "41,13 €"
for lid in oversized:
    assert request_list_price(dora, f"/entry/{lid}") == ""
    assert dora.get(f"/entry/{lid}").status_code == 200
    sql("DELETE FROM links WHERE id = ?", lid)
with A.app.test_request_context("/"), A.db() as conn:
    A.g.lang, A.g.admin = "de", True
    estimate_mail = A.status_mail(conn, A.get_entry(conn, o0), "x@example.org", "de")
for subtype in ("plain", "html"):
    body = estimate_mail.get_body((subtype,)).get_content()
    assert "Kosten (Schätzung)" in body and "41,13 €" in body
assert "Kostenaufstellung" not in page
assert "Druckzeit überschreiben (h:mm)" in page
assert admin.post(duration_path, data={"print_time": "3:00"}).status_code == 302
assert '<span class="big">60,71 €</span>' in dora.get(entry_path).data.decode()
assert request_list_price(dora) == "60,71 €"
assert admin.post(duration_path, data={"print_time": ""}).status_code == 302
assert '<span class="big">41,13 €</span>' in dora.get(entry_path).data.decode()
assert sql("SELECT price, paid FROM links WHERE id = ?", o0)[0] == (None, 0)
assert admin.post(estimate_path, data={"cost_estimate": "materials", "price_calculation": "advanced"}).status_code == 302
assert '<span class="big">1,27 €</span>' in dora.get(entry_path).data.decode()
assert admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "simple"}).status_code == 302
assert '<span class="big">2,03 €</span>' in dora.get(entry_path).data.decode()
assert admin.post(estimate_path, data={"cost_estimate": "materials"}).status_code == 302


for path in ("/settings/pay", f"/users/{did}/prepay", f"/users/{did}/credit", f"/entry/{o0}/paid", f"/entry/{o0}/price"):
    assert dora.post(path, data={"pay_mode": "order", "amount": "5", "price": "0"}).status_code == 403, path
assert admin.post("/settings/pay", data={"pay_mode": "quatsch"}).status_code == 400

# Modus „order“, nur Freunde mit Schalter
assert admin.post("/settings/pay", data={"pay_mode": "order", "pay_markup": "30"}).status_code == 302
oa = pay_order(dora)
assert paid(oa) == 0 and status(oa, "geplant") == 302 and status(oa, "gedruckt") == 302, "Schalter aus: Freund zahlt nichts"
admin.post(f"/users/{did}/prepay")
assert "Vorab zahlen: an" in admin.get("/users").data.decode()
o1 = pay_order(dora)
assert "1,65 €" in dora.get(f"/entry/{o1}").data.decode() and "€ offen" in admin.get("/").data.decode()
# Schätzung als Preis übernehmen: Knopf nur für die Werkstatt, setzt den Preis über /price
admin.post(estimate_path, data={"cost_estimate": "full", "price_calculation": "advanced", "filament_surcharge": "20", "power_watts": "0",
                                "energy_rate": "0", "labor_percent": "0", "labor_rate": "0", "upkeep_percent": "30", "print_rate": "0"})   # → 1,98 €
assert "Schätzung als Preis übernehmen (1,98 €)" in admin.get(f"/entry/{o1}").data.decode()
assert "Schätzung als Preis übernehmen" not in dora.get(f"/entry/{o1}").data.decode(), "Freund sieht den Knopf nicht"
assert admin.post(f"/entry/{o1}/price", data={"price": "1.98"}).status_code == 302 and sql("SELECT price FROM links WHERE id = ?", o1)[0][0] == 1.98
assert "Schätzung als Preis übernehmen" not in admin.get(f"/entry/{o1}").data.decode(), "schon übernommen: kein Knopf mehr"
admin.post(f"/entry/{o1}/price", data={"price": ""})
admin.post(estimate_path, data={"cost_estimate": "materials", "price_calculation": "simple"})
assert status(o1, "geplant") == 400 and sql("SELECT status FROM links WHERE id = ?", o1)[0][0] == "neu", "ohne Zahlung nicht geplant"
assert admin.post(f"/entry/{o1}/paid", data={"paid": "1"}).status_code == 302 and paid(o1) == 1
assert status(o1, "geplant") == 302
assert admin.post(f"/entry/{o1}/price", data={"price": "9"}).status_code == 400, "bezahlt: Preis fest"
o2 = pay_order(dora)
admin.post(f"/entry/{o2}/price", data={"price": "0"})
assert status(o2, "geplant") == 302, "Preis 0 = kostenlos"
o3 = pay_order(dora, volume=None)   # kein Volumen, also kein Preis
assert status(o3, "geplant") == 400 and admin.post(f"/entry/{o3}/paid", data={"paid": "1"}).status_code == 400
admin.post(f"/entry/{o3}/price", data={"price": "2,50"})
admin.post(f"/entry/{o3}/paid", data={"paid": "1"})
assert status(o3, "geplant") == 302 and sql("SELECT price FROM links WHERE id = ?", o3)[0][0] == 2.5
assert admin.post(f"/entry/{o1}/paid", data={"paid": "0"}).status_code == 302 and paid(o1) == 0

# Modus „credit“
admin.post("/settings/pay", data={"pay_mode": "credit", "pay_markup": "30"})
assert admin.post(f"/entry/{o1}/paid", data={"paid": "1"}).status_code == 400, "Haken nur im Modus order"
o4 = pay_order(dora)
assert paid(o4) == 0 and status(o4, "geplant") == 400
assert admin.post(f"/users/{did}/credit", data={"amount": "1"}).status_code == 302 and paid(o4) == 0 and bal() == 1.0
assert admin.post(f"/users/{did}/credit", data={"amount": "abc"}).status_code == 400
for amount in ("nan", "inf", "-inf"):
    assert admin.post(f"/users/{did}/credit", data={"amount": amount}).status_code == 400
assert admin.post(f"/users/{did}/credit", data={"amount": "-5"}).status_code == 400, "nicht unter 0"
admin.post(f"/users/{did}/credit", data={"amount": "5"})   # 6,00: nur o1 ist schon angenommen (geplant) und wird bezahlt
assert paid(o1) == 1 and paid(o4) == 0 and bal() == round(6 - 1.65, 2), "neu: noch nicht abgebucht, erst bei Annahme"
assert status(o4, "geplant") == 302 and paid(o4) == 1 and bal() == round(6 - 2 * 1.65, 2), "Annahme bucht ab"
page = dora.get("/me").data.decode()
assert "Dein Guthaben" in page and "2,70 €" in page, "Profil zeigt Guthaben"
assert status(o4, "abgelehnt") == 302 and paid(o4) == 0 and bal() == round(6 - 1.65, 2), "abgelehnt: Geld zurück"
assert status(o4, "abgelehnt") == 302 and bal() == round(6 - 1.65, 2), "nicht doppelt erstatten"
real_volume, A.volume_cm3 = A.volume_cm3, lambda *a: 100.0   # Datei mit Volumen: Preis steht schon beim Einreichen fest
o5 = int(dora.post("/orders", data={"model": (io.BytesIO(STL), "p.stl"), "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
A.volume_cm3 = real_volume
assert paid(o5) == 0 and bal() == round(6 - 1.65, 2), "beim Einreichen wird nichts abgebucht"
assert status(o5, "geplant") == 302 and paid(o5) == 1 and bal() == round(6 - 2 * 1.65, 2), "bei Annahme abgebucht"
assert status(o4, "neu") == 302 and paid(o4) == 0 and bal() == round(6 - 2 * 1.65, 2), "wieder geöffnet: neu, noch nichts abgebucht"
assert status(o4, "geplant") == 302 and paid(o4) == 1 and bal() == round(6 - 3 * 1.65, 2), "wieder angenommen: abgebucht"
os_ = int(dora.post("/orders", data={"model": (io.BytesIO(STEP), "m.step"), "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
dora.post(f"/entry/{os_}/measure", data={"volume": "0.001"})   # Freund meldet ein winziges Volumen, um den Preis zu drücken
assert paid(os_) == 0 and status(os_, "geplant") == 400, "STEP: Preis nie aus dem Browser-Volumen"
admin.post("/settings/pay", data={"pay_mode": ""})
assert status(o4, "geplant") == 302 and "Dein Guthaben" not in dora.get("/me").data.decode(), "Modus aus"
# Ablauf-Leiste: zuletzt erreichter Schritt ist „cur“, erledigte zeigen ein Häkchen
fid_ = int(admin.post("/orders", data={"url": "http://127.0.0.1/flow", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
page = admin.get(f"/entry/{fid_}").data.decode()
assert page.count('class="done cur"') == 1 and page.count('class="off"') == 2, "neu: Schritt 1 aktuell"
admin.post(f"/entry/{fid_}/status", data={"status": "gedruckt"})
page = admin.get(f"/entry/{fid_}").data.decode()
assert " cur" not in page.split('class="flow')[1].split("</ol>")[0] and page.count('class="done"') >= 3, "gedruckt: alle erledigt"
admin.post(f"/entry/{fid_}/status", data={"status": "abgelehnt"})
assert 'class="stop"' in admin.get(f"/entry/{fid_}").data.decode()
# Versand (Issue #14): Unterwegs und Zugestellt hängen sich hinter „Gedruckt“, nur bei verschickten Aufträgen
admin.post(f"/entry/{fid_}/status", data={"status": "gedruckt"})
assert admin.get(f"/entry/{fid_}").data.decode().count("<li ") == 3, "Abholen: Leiste bleibt bei 3 Schritten"
admin.post(f"/entry/{fid_}/status", data={"status": "unterwegs"})
page = admin.get(f"/entry/{fid_}").data.decode()
assert page.count("<li ") == 5 and page.count('class="done cur"') == 1, "unterwegs: 5 Schritte, Zustellung steht aus"
admin.post(f"/entry/{fid_}/status", data={"status": "zugestellt"})
assert admin.get(f"/entry/{fid_}").data.decode().count('class="done"') >= 4
assert anna.post(f"/entry/{fid_}/status", data={"status": "zugestellt"}).status_code in (403, 404), "nur die Werkstatt"
# Preis aushandeln (Issue #13): Angebot → Gegenvorschlag → Annahme; vorher wird nicht gedruckt
dn = int(dora.post("/orders", data={"url": "http://127.0.0.1/deal", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
assert dora.post(f"/entry/{dn}/price", data={"price": "5", "offer": "1"}).status_code == 403, "Angebot nur von der Werkstatt"
assert admin.post(f"/entry/{dn}/price", data={"price": "", "offer": "1"}).status_code == 400, "Angebot braucht Preis"
admin.post(f"/entry/{dn}/price", data={"price": "40", "offer": "1"})
assert "Angebot der Werkstatt" in dora.get(f"/entry/{dn}").data.decode() and "40,00" in dora.get(f"/entry/{dn}").data.decode()
assert status(dn, "geplant") == 400, "offenes Angebot: nicht drucken"
assert status(dn, "geplant") == 400, "bei offenem Angebot wird nicht geplant"
_r = admin.post(f"/entry/{dn}/status", data={"status": "geplant"})
assert "text/html" in _r.content_type and "noch nicht abgemacht" in _r.data.decode() and "Bad Request" not in _r.data.decode(), "Fehler als verständliche HTML-Seite"
_r = client().post(f"/entry/{dn}/status", data={"status": "geplant"})
assert _r.status_code == 403 and "nicht angemeldet" in _r.data.decode() and "<html" in _r.data.decode(), "abgelaufene Sitzung: klare Meldung"
_r = admin.post(f"/entry/{dn}/price", data={"price": "abc"})
assert _r.status_code == 400 and "als Zahl" in _r.data.decode(), "Preis kein Zahl: klare Meldung"
A.app.config["PROPAGATE_EXCEPTIONS"] = False
_ge = A.get_entry
A.get_entry = lambda *a: 1 / 0
_r = admin.get(f"/entry/{dn}")
A.get_entry = _ge
assert _r.status_code == 500 and "<html" in _r.data.decode() and "Internal Server Error" not in _r.data.decode(), "500 als HTML-Seite"
assert admin.post("/settings/currency", data={"currency": "XYZ"}).status_code == 400
assert admin.post("/settings/currency", data={"currency": "USD"}).status_code == 302
_h = admin.get(f"/entry/{dn}").data.decode()
assert "USD" in _h and "Neues Angebot" in _h, "Währung USD im Auftrag"
assert "USD" in admin.get("/settings?tab=werkstatt&sub=preise").data.decode()
with A.app.test_request_context():
    assert A.money(12.5) == "12,50 USD"
assert admin.post("/settings/currency", data={"currency": "SAR"}).status_code == 302
assert 'value="SAR" selected' in admin.get("/settings?tab=werkstatt&sub=preise").data.decode()
assert "SAR/kg" in admin.get("/settings?tab=filamente").data.decode()
with A.app.test_request_context():
    assert A.money(12.5) == "12,50 SAR"
assert admin.post("/settings/currency", data={"currency": "EUR"}).status_code == 302
# Aussehen: Design und Werkstattname (nur Werkstatt), ungültiges Design abgelehnt, Name wird escaped und gekürzt
assert 'data-design="werkstatt"' in admin.get("/").data.decode() and "<span>Please<b>Print</b>it</span>" in admin.get("/").data.decode()
assert admin.post("/settings/look", data={"design": "grell", "shop_name": "X"}).status_code == 400
assert dora.post("/settings/look", data={"design": "wald", "shop_name": "X"}).status_code == 403
assert admin.post("/settings/look", data={"design": "blueprint", "shop_name": "  <b>Kunst</b>  Werk" + "x" * 50}).status_code == 302
_h = admin.get("/").data.decode()
assert 'data-design="blueprint"' in _h and "&lt;b&gt;Kunst&lt;/b&gt; Werkx" in _h and "<b>Kunst</b>" not in _h and "x" * 41 not in _h
assert 'data-design="blueprint"' in A.app.test_client().get("/").data.decode(), "Design auch auf der Anmeldeseite"
for _d in A.DESIGNS:   # jedes Design lässt sich wählen und landet im HTML
    assert admin.post("/settings/look", data={"design": _d, "shop_name": ""}).status_code == 302
    assert f'data-design="{_d}"' in admin.get("/").data.decode() and f'value="{_d}" checked' in admin.get("/settings?tab=werkstatt").data.decode(), _d
assert admin.post("/settings/look", data={"design": "werkstatt", "shop_name": ""}).status_code == 302
# Mails im Aussehen der Werkstatt: Name im Kopf und in der Fußzeile (HTML und Klartext), Absendername, Akzentfarbe, Logo in Farbe
import email.utils
from PIL import Image as _Img
def _status_mail():
    with A.app.test_request_context("/"):
        A.g.lang, A.g.admin = "de", True   # als Werkstatt
        with A.db() as _c:
            return A.status_mail(_c, A.get_entry(_c, w_id), "x@example.org", "de")
def _logo(m):
    return [p.get_content() for p in m.walk() if p.get_content_type() == "image/png"][0]
os.environ["SMTP_FROM"] = "werkstatt@example.org"
_default = _status_mail()
assert "Please<span" in _default.get_body(("html",)).get_content() and "PleasePrintit –" in _default.get_body(("plain",)).get_content()
assert "weil du in PleasePrintit eine" in _default.get_body(("plain",)).get_content() and _logo(_default) == open(A.mail.LOGO, "rb").read()
assert email.utils.parseaddr(_default["From"]) == ("", "werkstatt@example.org"), "ohne Namen bleibt der Absender wie bisher"
for _d in A.DESIGNS:
    assert admin.post("/settings/look", data={"design": _d, "shop_name": "Mia <Druck>"}).status_code == 302
    _m = _status_mail(); _h = _m.get_body(("html",)).get_content(); _t = _m.get_body(("plain",)).get_content()
    _lk = A.MAIL_LOOK[_d]
    assert "Mia &lt;Druck&gt;" in _h and "Please<span" not in _h and _lk["acc"] in _h and "weil du in Mia &lt;Druck&gt; eine" in _h, _d
    assert _t.startswith("Mia <Druck> –") and "weil du in Mia <Druck> eine E-Mail-Adresse" in _t and "PleasePrintit" not in _t, _d
    assert email.utils.parseaddr(_m["From"]) == ("Mia <Druck>", "werkstatt@example.org"), _d
    _px = _Img.open(__import__("io").BytesIO(_logo(_m))).convert("RGB").getpixel((5, 5))
    assert "#%02x%02x%02x" % _px == _lk["logo"], (_d, _px)
del os.environ["SMTP_FROM"]
assert admin.post("/settings/look", data={"design": "werkstatt", "shop_name": ""}).status_code == 302
_r = admin.get("/gibt-es-nicht")
assert _r.status_code == 404 and "<html" in _r.data.decode() and "existiert nicht" in _r.data.decode(), "404 als HTML-Seite"
assert "Als abgemacht eintragen" in admin.get(f"/entry/{dn}").data.decode(), "Werkstatt kann Angebot als abgemacht eintragen"
assert dora.post(f"/entry/{dn}/deal", data={"act": "counter", "price": "30"}).status_code == 302
assert "Gegenvorschlag: 30,00" in admin.get(f"/entry/{dn}").data.decode() and status(dn, "geplant") == 400
assert dora.post(f"/entry/{dn}/deal", data={"act": "accept"}).status_code == 400, "Freund kann seinen Gegenvorschlag nicht annehmen"
assert admin.post(f"/entry/{dn}/deal", data={"act": "accept"}).status_code == 302
assert sql("SELECT deal, price FROM links WHERE id = ?", dn)[0] == ("agreed", 30.0)
assert status(dn, "geplant") == 302, "abgemacht: es darf gedruckt werden"
assert anna.post(f"/entry/{dn}/deal", data={"act": "accept"}).status_code == 404, "fremde Aufträge unsichtbar"
# Sendungsnummer: wird beim Setzen auf „Unterwegs“ gespeichert und steht in Mail und Auftrag; Freunde können sie nicht setzen
ben.post("/me", data={"email": "ben@example.org"})
os.environ["SMTP_HOST"] = "smtp.example.org"
n_sent = len(sent)
assert ben.post(f"/entry/{w_id}/status", data={"status": "unterwegs", "tracking": "x"}).status_code == 403
admin.post(f"/entry/{w_id}/status", data={"status": "unterwegs", "tracking": " JJD0001 <b> "})
m = sent[-1]
assert len(sent) == n_sent + 1 and "Unterwegs" in m["Subject"]
assert "JJD0001 &lt;b&gt;" in m.get_body(("html",)).get_content() and "JJD0001 <b>" in m.get_body(("plain",)).get_content()
assert "JJD0001 &lt;b&gt;" in ben.get(f"/entry/{w_id}").data.decode(), "Freund sieht die Nummer, HTML maskiert"
admin.post(f"/entry/{w_id}/status", data={"status": "zugestellt"})   # ohne Feld: Nummer bleibt
assert sql("SELECT tracking FROM links WHERE id = ?", w_id)[0][0] == "JJD0001 <b>"
admin.post(f"/entry/{w_id}/status", data={"status": "unterwegs", "tracking": "https://track.example/1"})
assert 'href="https://track.example/1"' in ben.get(f"/entry/{w_id}").data.decode(), "Link wird klickbar"
admin.post(f"/entry/{w_id}/status", data={"status": "unterwegs", "tracking": "javascript:alert(1)"})
assert "href=\"javascript" not in ben.get(f"/entry/{w_id}").data.decode(), "nur http(s) wird zum Link"
del os.environ["SMTP_HOST"]

# Abholung: Werkstatt schlägt Zeiten vor, der Freund wählt, danach „Abgeholt“
def wlabel(day, start, end):
    y, m, d = day.split("-")
    return f"{d}.{m}.{y}, {start}–{end}"


def slots(*rows):
    data = {"day": [], "start": [], "end": []}
    for day, start, end in rows:
        data["day"].append(day)
        data["start"].append(start)
        data["end"].append(end)
    return data


def pieces(user_id):
    with A.db() as c:
        return A.printed(c, user_id)[0]


def flowbar(html):
    return html.split('class="flow')[1].split("</ol>")[0]


soon = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
later = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
far = (datetime.now() + timedelta(days=121)).strftime("%Y-%m-%d")
lab1, lab2 = wlabel(soon, "18:00", "19:00"), wlabel(later, "17:00", "18:00")
hid = int(ben.post("/orders", data={"url": "http://127.0.0.1/holen", "title": "Holzeit", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
before = pieces(uid)
admin.post(f"/entry/{hid}/status", data={"status": "gedruckt"})
assert pieces(uid) == before + 1, "gedruckt zählt"
assert "Zeiten vorschlagen" in admin.get(f"/entry/{hid}").data.decode()
assert "Zeiten vorschlagen" not in ben.get(f"/entry/{hid}").data.decode(), "nur die Werkstatt schlägt vor"
r = admin.post(f"/entry/{hid}/status", data={"status": "abholung"})
assert r.status_code == 400 and "Formular" in r.data.decode() and sql("SELECT status FROM links WHERE id = ?", hid)[0][0] == "gedruckt"
for bad, text in (
        (slots((soon, "18:00", "19:00")), "zwei bis vier"),
        (slots((soon, "19:00", "18:00"), (later, "17:00", "18:00")), "nach dem Anfang"),
        (slots((past, "18:00", "19:00"), (later, "17:00", "18:00")), "Vergangenheit"),
        (slots((far, "18:00", "19:00"), (later, "17:00", "18:00")), "zu weit"),
        (slots((soon, "18:00", "19:00"), (soon, "18:00", "19:00")), "nur einmal"),
        (slots(("kein-datum", "18:00", "19:00"), (later, "17:00", "18:00")), "gültiges Datum")):
    r = admin.post(f"/entry/{hid}/windows", data=bad)
    assert r.status_code == 400 and text in r.data.decode() and sql("SELECT status FROM links WHERE id = ?", hid)[0][0] == "gedruckt", text
    assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", hid)[0][0] == 0
gid = int(ben.post("/orders", data={"url": "http://127.0.0.1/plan", "title": "Nochgeplant", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{gid}/status", data={"status": "geplant"})
r = admin.post(f"/entry/{gid}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
assert r.status_code == 400 and "jetzt nicht" in r.data.decode() and sql("SELECT status FROM links WHERE id = ?", gid)[0][0] == "geplant"
r = admin.post(f"/entry/{fid_}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
assert r.status_code == 400 and "mit Freund" in r.data.decode(), "eigener Auftrag"
deal = int(ben.post("/orders", data={"url": "http://127.0.0.1/deal2", "title": "Holdeal", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{deal}/price", data={"price": "5", "offer": "1"})
sql("UPDATE links SET status = 'gedruckt' WHERE id = ?", deal)
r = admin.post(f"/entry/{deal}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
assert r.status_code == 400 and "abgemacht" in r.data.decode() and sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", deal)[0][0] == 0
admin.post("/settings/pay", data={"pay_mode": "order", "pay_markup": "30"})
unpaid = pay_order(dora)
sql("UPDATE links SET status = 'gedruckt' WHERE id = ?", unpaid)
r = admin.post(f"/entry/{unpaid}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
assert r.status_code == 400 and "Noch nicht bezahlt" in r.data.decode()
assert sql("SELECT status FROM links WHERE id = ?", unpaid)[0][0] == "gedruckt"
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", unpaid)[0][0] == 0
admin.post("/settings/pay", data={"pay_mode": ""})
os.environ["SMTP_HOST"] = "smtp.example.org"
n_sent = len(sent)
assert admin.post(f"/entry/{hid}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00"))).status_code == 302
assert sql("SELECT status FROM links WHERE id = ?", hid)[0][0] == "abholung"
assert [tuple(r) for r in sql("SELECT day, start, end, chosen FROM windows WHERE link_id = ? ORDER BY day", hid)] == [
    (soon, "18:00", "19:00", 0), (later, "17:00", "18:00", 0)]
page = ben.get(f"/entry/{hid}").data.decode()
bar = flowbar(page)
assert lab1 in page and lab2 in page and "Diesen Termin" in page and "Unterwegs" not in bar and bar.count("<li ") == 5
assert anna.get(f"/entry/{hid}").status_code == 404
assert len(sent) == n_sent + 1 and lab1 in sent[-1].get_body(("html",)).get_content() and lab2 in sent[-1].get_body(("plain",)).get_content()
mid = pieces(uid)
sql("UPDATE links SET status = 'neu' WHERE id = ?", hid)
assert pieces(uid) == mid - 1, "neu zählt nicht"
sql("UPDATE links SET status = 'abgeholt' WHERE id = ?", hid)
assert pieces(uid) == mid, "abgeholt zählt"
sql("UPDATE links SET status = 'abholung' WHERE id = ?", hid)
assert pieces(uid) == mid, "abholung zählt"
open_pick = int(ben.post("/orders", data={"url": "http://127.0.0.1/offen", "title": "Holoffen", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{open_pick}/status", data={"status": "gedruckt"})
admin.post(f"/entry/{open_pick}/windows", data=slots((soon, "10:00", "11:00"), (later, "12:00", "13:00")))
assert admin.post(f"/entry/{open_pick}/status", data={"status": "abgeholt"}).status_code == 400
assert sql("SELECT status FROM links WHERE id = ?", open_pick)[0][0] == "abholung"
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", open_pick)[0][0] == 2
admin.post("/settings/notify", data={"notify_email": "werkstatt@example.de"})
w1, w2 = [r[0] for r in sql("SELECT id FROM windows WHERE link_id = ? ORDER BY day", hid)]
n_sent = len(sent)
assert ben.post(f"/entry/{hid}/window", data={"window": w1}).status_code == 302
assert sql("SELECT chosen FROM windows WHERE id = ?", w1)[0][0] == 1
assert sql("SELECT chosen FROM windows WHERE id = ?", w2)[0][0] == 0
assert len(sent) == n_sent + 1 and "hat einen Abholtermin gewählt" in sent[-1]["Subject"] and lab1 in sent[-1].get_body(("plain",)).get_content()
n_sent = len(sent)
assert ben.post(f"/entry/{hid}/window", data={"window": w2}).status_code == 302
assert sql("SELECT id FROM windows WHERE link_id = ? AND chosen = 1", hid)[0][0] == w2
assert len(sent) == n_sent + 1 and lab2 in sent[-1].get_body(("plain",)).get_content()
n_sent = len(sent)
assert ben.post(f"/entry/{hid}/window", data={"window": w2}).status_code == 302 and len(sent) == n_sent, "dieselbe Wahl: keine zweite Mail"
assert admin.post(f"/entry/{hid}/window", data={"window": w1}).status_code == 403
assert anna.post(f"/entry/{hid}/window", data={"window": w1}).status_code == 404
admin.post("/settings/notify", data={"notify_email": ""})
n_sent = len(sent)
assert admin.post(f"/entry/{hid}/windows", data=slots((soon, "16:00", "17:00"), (later, "18:00", "19:00"))).status_code == 302
assert sql("SELECT status FROM links WHERE id = ?", hid)[0][0] == "abholung"
assert sql("SELECT COALESCE(SUM(chosen), 0) FROM windows WHERE link_id = ?", hid)[0][0] == 0
assert len(sent) == n_sent + 1 and wlabel(soon, "16:00", "17:00") in sent[-1].get_body(("html",)).get_content()
w1 = sql("SELECT id FROM windows WHERE link_id = ? ORDER BY start", hid)[0][0]
ben.post(f"/entry/{hid}/window", data={"window": w1})
n_sent = len(sent)
assert admin.post(f"/entry/{hid}/status", data={"status": "abgeholt"}).status_code == 302
assert sql("SELECT status FROM links WHERE id = ?", hid)[0][0] == "abgeholt"
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", hid)[0][0] == 2
assert len(sent) == n_sent + 1 and "Abholtermin" in sent[-1].get_body(("plain",)).get_content() and wlabel(soon, "16:00", "17:00") in sent[-1].get_body(("html",)).get_content()
away = int(ben.post("/orders", data={"url": "http://127.0.0.1/wegwechsel", "title": "Holweg", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{away}/status", data={"status": "gedruckt"})
admin.post(f"/entry/{away}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
assert admin.post(f"/entry/{away}/status", data={"status": "unterwegs"}).status_code == 302
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", away)[0][0] == 0
jump = int(ben.post("/orders", data={"url": "http://127.0.0.1/sprung", "title": "Holsprung", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{jump}/status", data={"status": "gedruckt"})
assert admin.post(f"/entry/{jump}/status", data={"status": "abgeholt"}).status_code == 302
assert sql("SELECT status FROM links WHERE id = ?", jump)[0][0] == "abgeholt"
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", jump)[0][0] == 0
ship = flowbar(admin.get(f"/entry/{fid_}").data.decode())
assert "Abholung" not in ship and ship.count("<li ") == 5, "Versand-Leiste unverändert"
sql("UPDATE status_log SET at = '01.01.2020 10:00' WHERE link_id = ?", open_pick)
assert "Holoffen" in admin.get("/").data.decode(), "Abholung bleibt in der Warteschlange"
done_pick = int(ben.post("/orders", data={"url": "http://127.0.0.1/fertig", "title": "Holzu", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
admin.post(f"/entry/{done_pick}/status", data={"status": "gedruckt"})
admin.post(f"/entry/{done_pick}/windows", data=slots((soon, "18:00", "19:00"), (later, "17:00", "18:00")))
picked = sql("SELECT id FROM windows WHERE link_id = ? ORDER BY id", done_pick)[0][0]
ben.post(f"/entry/{done_pick}/window", data={"window": picked})
admin.post(f"/entry/{done_pick}/status", data={"status": "abgeholt"})
sql("UPDATE status_log SET at = '01.01.2020 10:00' WHERE link_id = ?", done_pick)
assert "Holzu" not in admin.get("/").data.decode() and "Holzu" in admin.get("/?archiv=1").data.decode()
gone = int(ben.post("/orders", data={"url": "http://127.0.0.1/wegdamit", "title": "Holwegdamit", "choice": f"r:{pid}"}).headers["Location"].rsplit("/", 1)[1])
sql("INSERT INTO windows (link_id, day, start, end) VALUES (?, ?, '10:00', '11:00')", gone, soon)
assert ben.post(f"/entry/{gone}/cancel").status_code == 302
assert sql("SELECT COUNT(*) FROM windows WHERE link_id = ?", gone)[0][0] == 0
del os.environ["SMTP_HOST"]

# Gleichzeitig: Ein Einladungslink ergibt auch bei zwei Anfragen im selben Moment nur ein Konto
import threading  # noqa: E402
admin.post("/users/invite")
once, gate, codes = token(), threading.Barrier(2), []


def redeem(name):
    c = client()
    gate.wait()
    r = c.post(f"/invite/{once}", data={"name": name, "password": "geheim123"})
    codes.append(r.status_code)
    if r.status_code == 400: print([l for l in r.data.decode().splitlines() if "err" in l])


pair = [threading.Thread(target=redeem, args=(n,)) for n in ("zwilling1", "zwilling2")]
[t.start() for t in pair]
[t.join() for t in pair]
assert sorted(codes) == [302, 404], codes
assert sql("SELECT COUNT(*) FROM users WHERE name LIKE 'zwilling%'")[0][0] == 1
assert not A.WRITE._is_owned()

# Systemsicherung: nur Werkstatt mit Passwort, ohne 3D-Dateien; Wiederherstellen ersetzt den Stand, Müll ändert nichts
assert ben.post("/settings/backup/download", data={"password": "adminpw"}).status_code == 403
assert admin.post("/settings/backup/download", data={"password": "falsch"}).status_code == 403
A.FAILS.clear()
open(os.path.join(A.IMAGES, "sicher.png"), "wb").write(b"bild")
open(os.path.join(A.MODELS, "gross.stl"), "wb").write(b"modell")
r = admin.post("/settings/backup/download", data={"password": "adminpw"})
saved = r.data
r.close()
with tarfile.open(fileobj=io.BytesIO(saved), mode="r:gz") as t_:
    names = t_.getnames()
assert "app.db" in names and "images/sicher.png" in names and not any(n.startswith("models") for n in names), names


def restore(data, pw="adminpw", who=None):
    return (who or admin).post("/settings/backup/restore", data={"password": pw, "backup": (io.BytesIO(data), "s.tar.gz")})


def archive(*entries):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t_:
        for name, content in entries:
            info = tarfile.TarInfo(name)
            info.size = len(content)
            t_.addfile(info, io.BytesIO(content))
    return buf.getvalue()


sqlite3.connect(A.DB, isolation_level=None).execute("INSERT INTO settings (key, value) VALUES ('probe', 'neu')")
os.remove(os.path.join(A.IMAGES, "sicher.png"))
assert restore(saved, who=ben).status_code == 403
assert restore(saved, pw="falsch").status_code == 403
A.FAILS.clear()
for bad in (b"kein archiv", archive(("../raus.txt", b"x")), archive(("app.db", b"kaputt")), archive(("images/a.png", b"x"))):
    assert restore(bad).status_code == 400
assert sqlite3.connect(A.DB).execute("SELECT 1 FROM settings WHERE key = 'probe'").fetchone()
assert ben.get("/new").status_code == 200
assert restore(saved).status_code == 200
assert ben.get("/new").status_code == 302, "alte Sitzung gilt nach dem Wiederherstellen nicht mehr"
for c_, n_ in ((anna, "anna"), (ben, "ben")):   # neu anmelden, ohne die Passwörter der früheren Schritte zu kennen
    with c_.session_transaction() as s_:
        s_["uid"] = sqlite3.connect(A.DB).execute("SELECT id FROM users WHERE name = ?", (n_,)).fetchone()[0]
        s_["epoch"] = sqlite3.connect(A.DB).execute("SELECT value FROM settings WHERE key = 'session_epoch'").fetchone()[0]
        s_["user_version"] = sqlite3.connect(A.DB).execute("SELECT session_version FROM users WHERE id = ?", (s_["uid"],)).fetchone()[0]
assert not sqlite3.connect(A.DB).execute("SELECT 1 FROM settings WHERE key = 'probe'").fetchone()
assert open(os.path.join(A.IMAGES, "sicher.png"), "rb").read() == b"bild"
assert any(n.startswith("vor-wiederherstellung-") for n in os.listdir(tmp))
os.remove(os.path.join(A.IMAGES, "sicher.png"))
os.remove(os.path.join(A.MODELS, "gross.stl"))
# Bambuddy: nur die Werkstatt; übernimmt neue Farben, ändert nichts doppelt, meldet Unbekanntes
assert ben.post("/settings/bambuddy", data={"bambuddy_url": "http://x"}).status_code == 403
assert ben.post("/settings/bambuddy/import").status_code == 403
assert admin.post("/settings/bambuddy", data={"bambuddy_url": "file:///etc"}).status_code == 400
assert admin.post("/settings/bambuddy", data={"bambuddy_url": "http://bambu.lan:8000/", "bambuddy_key": "k123"}).status_code == 302
assert "k123" not in str(sql("SELECT value FROM settings")), "Schlüssel nur verschlüsselt"
assert admin.post(f"/settings/filaments/{pid}/price", data={"density": "1.27"}).status_code == 302
spools = [{"material": "PETG", "subtype": "Basic", "color_name": "Testrot", "rgba": "FF0000FF", "cost_per_kg": 23},
          {"material": "PETG", "color_name": "Testrot", "rgba": "FF0000FF", "cost_per_kg": 41},
          {"material": "PETG", "cost_per_kg": "unbekannt"},
          {"material": "PETG", "cost_per_kg": float("inf")},
          {"material": "PETG", "cost_per_kg": True},
          {"material": "PETG", "cost_per_kg": 100, "archived_at": "2026-01-01"},
          {"material": "PLA", "subtype": "Matte", "color_name": "Testblau", "rgba": "0000FFFF"},
          {"material": "PC", "cost_per_kg": 1260},
          {"material": "Holz", "color_name": "Eiche", "rgba": "AA8800FF"},
          {"material": "PLA", "color_name": "Alt", "rgba": "000000FF", "archived_at": "2026-01-01"}]
assert not sql("SELECT id FROM filaments WHERE name = 'PC'")
seen = []
real_fetch_spools = A.fetch_spools
A.fetch_spools = lambda url, key: seen.append((url, key)) or spools
A.fetch_bambuddy_settings = lambda *_: ("EUR", 20)
page = admin.post("/settings/bambuddy/import").data.decode()
assert seen == [("http://bambu.lan:8000", "k123")] and "2 neue Farben" in page and "Holz Eiche" in page
assert "0 neue Farben" in admin.post("/settings/bambuddy/import").data.decode()
fid, price = sql("SELECT id, price_kg FROM filaments WHERE name = 'PETG'")[0]
assert price == 41, price
assert sql("SELECT price_kg FROM filaments WHERE name = 'PC'")[0][0] == 1260
sync_path = "/settings/bambuddy/sync-settings"
assert ben.post(sync_path, data={"minutes": "1", "price_rule": "median"}).status_code == 403
assert admin.post(sync_path, data={"minutes": "-1", "price_rule": "highest"}).status_code == 400
assert admin.post(sync_path, data={"minutes": "1.5", "price_rule": "highest"}).status_code == 400
assert admin.post(sync_path, data={"minutes": "1", "price_rule": "cheapest"}).status_code == 400
assert A.sync_bambuddy(scheduled=True) is None and len(seen) == 2
assert admin.post(sync_path, data={"minutes": "1", "price_rule": "median"}).status_code == 302
page = admin.get("/settings?tab=filamente", headers={"Accept-Language": "en"}).data.decode()
assert "Sync now" in page and 'value="median" selected' in page
assert "Manually entered prices are kept." in page and 'name="convert_currency"' not in page
assert A.sync_bambuddy(scheduled=True) is None and len(seen) == 2  # Handabruf zählt für den Takt

def next_sync():
    with A.db() as con:
        A.put_setting(con, "bambuddy_last_attempt", 0)

next_sync()
A.sync_bambuddy(scheduled=True)
assert len(seen) == 3 and sql("SELECT price_kg FROM filaments WHERE id = ?", fid)[0][0] == 32
assert A.sync_bambuddy(scheduled=True) is None and len(seen) == 3
assert admin.post(f"/settings/filaments/{fid}/price", data={"price_kg": "32", "original_price_kg": "32", "density": "1.29"}).status_code == 302
spools[1]["cost_per_kg"] = 45
assert admin.post("/settings/bambuddy/import").status_code == 200
assert sql("SELECT price_kg FROM filaments WHERE id = ?", fid)[0][0] == 34
assert admin.post(f"/settings/filaments/{fid}/price",
                  data={"price_kg": "32", "original_price_kg": "32.0", "density": "1.30"}).status_code == 302
assert sql("SELECT price_kg, density FROM filaments WHERE id = ?", fid)[0] == (34, 1.30)
assert admin.post(f"/settings/filaments/{fid}/price", data={"price_kg": "30", "original_price_kg": "34", "density": "1.29"}).status_code == 302
assert admin.post("/settings/bambuddy/import").status_code == 200
assert sql("SELECT price_kg FROM filaments WHERE id = ?", fid)[0][0] == 30

def failed_fetch(*_args):
    raise OSError("Verbindung fehlgeschlagen")

A.fetch_spools = failed_fetch
assert admin.post("/settings/bambuddy/import").status_code == 502
assert "Letzte Bambuddy-Synchronisierung fehlgeschlagen." in admin.get("/settings?tab=filamente").data.decode()
assert sql("SELECT price_kg FROM filaments WHERE id = ?", fid)[0][0] == 30

def changed_connection(*_args):
    assert A.sync_bambuddy() is None  # paralleler Abruf läuft bereits
    assert admin.post("/settings/bambuddy", data={"bambuddy_url": "http://other.lan"}).status_code == 302
    return [{"material": "ASA", "color_name": "Veraltet", "rgba": "123456FF", "cost_per_kg": 100}]

A.fetch_spools = changed_connection
assert admin.post("/settings/bambuddy/import").status_code == 409
assert not sql("SELECT name FROM colors WHERE name = 'Veraltet'")
assert sql("SELECT f.name, c.hex FROM colors c JOIN filaments f ON f.id = c.filament_id WHERE c.name LIKE 'Test%' ORDER BY c.name") \
    and [tuple(r) for r in sql("SELECT f.name, c.hex FROM colors c JOIN filaments f ON f.id = c.filament_id "
                               "WHERE c.name LIKE 'Test%' ORDER BY c.name")] == [("PLA Matt", "#0000ff"), ("PETG", "#ff0000")]
# Bambuddy-Währung übernehmen und nur importierte Preise umrechnen.
sql("UPDATE filaments SET bambuddy_price_currency = NULL WHERE name = 'PC'")
assert admin.post("/settings/currency", data={"currency": "PLN"}).status_code == 302
assert sql("SELECT price_kg, bambuddy_price_currency FROM filaments WHERE name = 'PC'")[0] == (1260, "EUR")
with A.db() as con:
    assert A.estimate(con, {"volume": 100, "filament": "PC", "qty": 1})[1] is None
assert 'value="PLN" selected' in admin.get("/settings?tab=werkstatt&sub=preise").data.decode()
assert admin.post(sync_path, data={"minutes": "0", "price_rule": "median"}).status_code == 302
A.fetch_spools = lambda *_: [
    {"material": "HIPS", "cost_per_kg": 3.06},
    {"material": "TPU", "cost_per_kg": 10},
    {"material": "TPU", "cost_per_kg": 15},
    {"material": "PETG", "cost_per_kg": 99},
]
A.fetch_bambuddy_settings = lambda *_: ("USD", 20)
pairs = []
A.fetch_exchange_rate = lambda source, target, _hour: pairs.append((source, target)) or 3.75
assert admin.post("/settings/bambuddy/import").status_code == 200
assert pairs == [("USD", "PLN")]
assert sql("SELECT price_kg FROM filaments WHERE name = 'HIPS'")[0][0] == 11.48
assert sql("SELECT price_kg FROM filaments WHERE name = 'TPU'")[0][0] == 46.88
assert sql("SELECT price_kg FROM filaments WHERE name = 'PETG'")[0][0] == 30

saved_spools = A.fetch_spools
A.fetch_spools = lambda *_: [{"material": "TPU", "color_name": "Zu teuer", "rgba": "123456FF", "cost_per_kg": 500000}]
assert admin.post("/settings/bambuddy/import").status_code == 502
assert sql("SELECT price_kg FROM filaments WHERE name = 'TPU'")[0][0] == 46.88
assert not sql("SELECT name FROM colors WHERE name = 'Zu teuer'")
A.fetch_spools = saved_spools

with A.app.test_request_context("/settings"):
    with A.db() as con:
        assert A.estimate(con, {"volume": 100, "filament": "TPU", "qty": 1})[1] is not None
    assert admin.post("/settings/currency", data={"currency": "EUR"}).status_code == 302
    assert A.cur_code() == "PLN"

with A.db() as con:
    assert A.estimate(con, {"volume": 100, "filament": "TPU", "qty": 1})[1] is None
    assert A.estimate(con, {"volume": 100, "filament": "PETG", "qty": 1})[1] is not None

def exchange_offline(*_):
    raise OSError("Wechselkurs nicht erreichbar")

A.fetch_exchange_rate = exchange_offline
assert admin.post("/settings/bambuddy/import").status_code == 502
assert sql("SELECT price_kg FROM filaments WHERE name = 'TPU'")[0][0] == 46.88
A.fetch_bambuddy_settings = lambda *_: ("EUR", 20)
assert admin.post("/settings/bambuddy/import").status_code == 200
assert sql("SELECT price_kg FROM filaments WHERE name = 'TPU'")[0][0] == 12.5
# Fehlende importierte Farben ausblenden, vorhandene manuelle Farben behalten.
pc_id = sql("SELECT id FROM filaments WHERE name = 'PC'")[0][0]
assert admin.post(f"/settings/filaments/{pc_id}/colors", data={"name": "Lokal", "hex": "#123456"}).status_code == 302
inventory = [
    {"material": "PC", "color_name": "Reserve", "rgba": "AABBCCFF", "label_weight": 1000, "weight_used": 910, "low_stock_threshold_pct": 5},
    {"material": "PC", "color_name": "Reserve", "rgba": "AABBCCFF", "label_weight": 1000, "weight_used": 800},
    {"material": "PC", "color_name": "Fast leer", "rgba": "AADDBBFF", "label_weight": 1000, "weight_used": 990,
     "low_stock_threshold_pct": 5},
    {"material": "PC", "color_name": "Verschwindet", "rgba": "BBAADDFF", "label_weight": 1000, "weight_used": 100},
    {"material": "PC", "color_name": "Lokal", "rgba": "123456FF", "label_weight": 1000, "weight_used": 995},
]
A.fetch_spools = lambda *_: inventory
assert admin.post("/settings/bambuddy/import").status_code == 200
color_ids = dict(sql("SELECT name, id FROM colors WHERE filament_id = ?", pc_id))
assert {"Reserve", "Fast leer", "Verschwindet", "Lokal"} <= color_ids.keys()
stocks = dict(sql("SELECT name, bambuddy_stock FROM colors WHERE filament_id = ?", pc_id))
assert stocks["Reserve"] == "available", stocks  # Genau der Grenzwert zählt nicht als niedrig.
assert stocks["Lokal"] == "low"
inventory[0]["low_stock_threshold_pct"] = 10
inventory[1]["weight_used"] = 810
inventory[2]["weight_used"] = 1000
inventory[3]["archived_at"] = "2026-12-04"
inventory.pop()
page = admin.post("/settings/bambuddy/import").data.decode()
assert "Fast leer" not in page and "Verschwindet" not in page and "Lokal" in page
assert "2 nicht verfügbare Farben ausgeblendet" in page and page.count("Niedriger Bestand") == 1
assert sql("SELECT bambuddy_stock FROM colors WHERE id = ?", color_ids["Reserve"])[0][0] == "low"
assert sql("SELECT bambuddy_stock FROM colors WHERE id = ?", color_ids["Lokal"])[0][0] is None
picker = ben.get("/new")
assert picker.status_code == 200
picker_html = picker.data.decode()
assert picker_html.count('class="chip-stock-label"') == 1
assert 'class="chip-low-stock"' in picker_html and "Reserve" in picker_html
assert "Fast leer" not in picker_html and "Lokal" in picker_html
with A.app.test_request_context(), A.db() as con:
    A.g.admin = False
    assert A.parse_choice(con, f"c:{color_ids['Fast leer']}") is None
    assert A.parse_choice(con, f"c:{color_ids['Lokal']}") is not None
inventory[2]["weight_used"] = 0
assert admin.post("/settings/bambuddy/import").status_code == 200
with A.app.test_request_context(), A.db() as con:
    A.g.admin = False
    assert A.parse_choice(con, f"c:{color_ids['Fast leer']}") is not None

saved_preview = A.preview
saved_store_model = A.store_model
choice = f"c:{color_ids['Fast leer']}"

def deplete_color():
    inventory[2]["weight_used"] = 1000
    assert admin.post("/settings/bambuddy/import").status_code == 200

def slow_preview(*args):
    deplete_color()
    return {"error": None, "title": None, "site": None, "image": None}

A.preview = slow_preview
r = admin.post("/orders", data={"url": "http://127.0.0.1/stock-race", "choice": choice})
assert r.status_code == 400 and "nicht mehr verfügbar" in r.data.decode()
A.preview = saved_preview

inventory[2]["weight_used"] = 0
assert admin.post("/settings/bambuddy/import").status_code == 200

def slow_store(f):
    model = saved_store_model(f)
    deplete_color()
    return model

A.store_model = slow_store
files_before = set(os.listdir(A.MODELS))
r = admin.post("/orders", data={"model": (io.BytesIO(STL), "stock-race.stl"), "choice": choice})
assert r.status_code == 400 and "nicht mehr verfügbar" in r.data.decode()
assert set(os.listdir(A.MODELS)) == files_before
A.store_model = saved_store_model

sql("INSERT INTO links (title, url, status, filament, color, color_hex) VALUES (?, ?, ?, ?, ?, ?)",
    "Lagerbestand-Druck", "http://127.0.0.1/stock-repeat", "gedruckt", "PC", "Fast leer", "#aaddbb")
printed_stock_id = sql("SELECT id FROM links WHERE title = 'Lagerbestand-Druck'")[0][0]
assert "Fast leer" in admin.get(f"/entry/{printed_stock_id}").data.decode()
assert admin.post(f"/entry/{printed_stock_id}/repeat").status_code == 400
inventory[2]["weight_used"] = 0
assert admin.post("/settings/bambuddy/import").status_code == 200
assert admin.post(f"/entry/{printed_stock_id}/repeat").status_code == 302

A.fetch_spools = real_fetch_spools
for malformed in ([{}], [{"material": None}], [{"material": "PC", "color_name": []}]):
    A.fetch_bambuddy = lambda *_, payload=malformed: payload
    assert admin.post("/settings/bambuddy/import").status_code == 502
    assert sql("SELECT bambuddy_stock FROM colors WHERE id = ?", color_ids["Fast leer"])[0][0] == "available"

# Spoolman: nur Werkstatt; neue Farben, leere für Freunde weg, Preis nur wenn teurer und gleiche Währung
assert ben.post("/settings/spoolman", data={"spoolman_url": "http://x"}).status_code == 403
assert ben.post("/settings/spoolman/import").status_code == 403
assert admin.post("/settings/spoolman", data={"spoolman_url": "file:///etc"}).status_code == 400
assert admin.post("/settings/spoolman", data={"spoolman_url": "http://spool.lan:7912/"}).status_code == 302
assert admin.post("/settings/currency", data={"currency": "EUR"}).status_code == 302


def spool(name, left, price=None, material="ASA", archived=False):
    return {"remaining_weight": left, "price": price, "archived": archived,
            "filament": {"material": material, "name": name, "color_hex": "AA11BB", "weight": 1000, "price": None}}


stock = [spool("Spool-Lila", 500, 30), spool("Spool-Lila", 0, 99), spool("Spool-Grau", 800, 20), spool("Spool-Weg", 0),
         spool("Holzig", 100, material="Holz")]
calls = []
A.fetch_spoolman = lambda url: (calls.append(1) or (stock, "EUR"))
due = lambda: sqlite3.connect(A.DB, isolation_level=None).execute("UPDATE settings SET value = 0 WHERE key = 'spoolman_last_attempt'")  # noqa: E731
assert "Nach dem ersten Import" in admin.get("/settings?tab=filamente").data.decode()
assert admin.post("/settings/spoolman/sync-settings", data={"minutes": "5"}).status_code == 302
assert A.sync_spoolman(scheduled=True) is None and not calls, "Zeitplan erst nach dem ersten Import von Hand"
page = admin.post("/settings/spoolman/import").data.decode()
assert "3 neue Farben, 1 Preise" in page and "Holz Holzig" not in page, page[page.find("Aus Spoolman"):][:300]
assert sql("SELECT density FROM filaments WHERE name = 'Holz'") == [(1.24,)], "eigene Sorte aus Spoolman (Issue #29)"
# Zeitplan: nach dem ersten Import, nur wenn fällig, 0 = aus, Fehler werden gemerkt, neue Adresse beginnt von vorn
assert 'id="spoolman-sync"' in page and 'name="minutes"' in page and "Nach dem ersten Import" not in page and len(calls) == 1
assert A.sync_spoolman(scheduled=True) is None and len(calls) == 1, "noch nicht fällig"
due()
assert A.sync_spoolman(scheduled=True) is not None and len(calls) == 2, "fällig"
assert admin.post("/settings/spoolman/sync-settings", data={"minutes": "0"}).status_code == 302
due()
assert A.sync_spoolman(scheduled=True) is None and len(calls) == 2, "0 = aus"
assert admin.post("/settings/spoolman/sync-settings", data={"minutes": "99999"}).status_code == 400
assert ben.post("/settings/spoolman/sync-settings", data={"minutes": "5"}).status_code == 403
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5"})
A.fetch_spoolman = lambda url: (_ for _ in ()).throw(OSError("weg"))
due()
try:
    A.sync_spoolman(scheduled=True)
    raise AssertionError("Fehler erwartet")
except OSError:
    pass
assert "Letzter Spoolman-Abgleich fehlgeschlagen" in admin.get("/settings?tab=filamente").data.decode()
A.fetch_spoolman = lambda url: (calls.append(1) or (stock, "EUR"))
with (patch.object(A, "sync_spoolman", side_effect=[RuntimeError("unerwartet"), None]) as sync,
      patch.object(A.time, "sleep", side_effect=[None, KeyboardInterrupt]),
      patch.object(A.app.logger, "exception") as log):
    try:
        A.run_spoolman_sync()
    except KeyboardInterrupt:
        pass
    assert sync.call_count == 2 and log.call_count == 1, "Thread überlebt einen unerwarteten Fehler"
assert admin.post("/settings/spoolman", data={"spoolman_url": "http://andere.lan:7912"}).status_code == 302
assert "Nach dem ersten Import" in admin.get("/settings?tab=filamente").data.decode()
due()
assert A.sync_spoolman(scheduled=True) is None, "neue Adresse: erst wieder von Hand importieren"
assert admin.post("/settings/spoolman", data={"spoolman_url": "http://spool.lan:7912/"}).status_code == 302
aid = sql("SELECT id FROM filaments WHERE name = 'ASA'")[0][0]
assert sql("SELECT price_kg FROM filaments WHERE id = ?", aid)[0][0] == 30
sqlite3.connect(A.DB, isolation_level=None).execute("UPDATE filaments SET price_kg = 40 WHERE id = ?", (aid,))
stock[2] = spool("Spool-Grau", None, 20, archived=True)
page = admin.post("/settings/spoolman/import").data.decode()
assert sql("SELECT price_kg FROM filaments WHERE id = ?", aid)[0][0] == 40, "billiger überschreibt nicht"
assert "1 Farben leer" in page and "leer, für Freunde ausgeblendet" in page and "Spool-Grau" in page
friend_page = ben.get("/new").data.decode()
assert "Spool-Lila" in friend_page and "Spool-Grau" not in friend_page
grey = sql("SELECT id FROM colors WHERE name = 'Spool-Grau'")[0][0]
assert ben.post("/orders", data={"url": "http://127.0.0.1/x", "choice": f"c:{grey}"}).status_code == 400
A.fetch_spoolman = lambda url: ([spool("Spool-Grau", 300, 90)], "USD")
page = admin.post("/settings/spoolman/import").data.decode()
assert "Spoolman rechnet in USD" in page and sql("SELECT price_kg FROM filaments WHERE id = ?", aid)[0][0] == 40
assert "Spool-Grau" in ben.get("/new").data.decode(), "wieder da"
sqlite3.connect(A.DB, isolation_level=None).execute("UPDATE colors SET empty = 1 WHERE id = ?", (grey,))
assert admin.post("/settings/spoolman", data={"spoolman_url": ""}).status_code == 302
assert not sql("SELECT 1 FROM colors WHERE empty")

# Issue #29: eigene Sorten aus Spoolman, Mehrfarben, Zuordnung über die Spoolman-ID, Entferntes ausblenden, Preisstrategie
assert admin.post("/settings/spoolman", data={"spoolman_url": "http://spool.lan:7912/"}).status_code == 302


def sm(fid, material, name, left=500, price=None, hexes=None, density=1.24, archived=False):
    f = {"id": fid, "material": material, "name": name, "density": density, "weight": 1000}
    f.update({"multi_color_hexes": hexes} if hexes else {"color_hex": "0A2989FF"})
    return {"remaining_weight": left, "initial_weight": 1000, "price": price, "archived": archived, "filament": f}


manual_fid = sql("SELECT id FROM filaments ORDER BY id LIMIT 1")[0][0]
sqlite3.connect(A.DB, isolation_level=None).execute(
    "INSERT INTO colors (filament_id, name, hex) VALUES (?, 'Handarbeit', '#123456')", (manual_fid,))
shelf = [sm(101, "PLA Basic", "Blue", price=20), sm(101, "PLA Basic", "Blue", price=30),
         sm(102, "PETG Matte", "Violet", density=1.27, price=25),
         sm(103, "PLA Silk", "Gilded Rose", hexes="FF9425FF,C16784FF"), sm(104, "PLA Basic", "Leer", left=0)]
A.fetch_spoolman = lambda url: (shelf, "EUR")
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5", "price": "avg"})
page = admin.post("/settings/spoolman/import").data.decode()
got = {(r[0], r[1]): r[2:] for r in sql("SELECT f.name, c.name, c.hex, c.spoolman_id, c.empty, f.density, f.price_kg "
                                         "FROM colors c JOIN filaments f ON f.id = c.filament_id")}
assert got[("PLA Basic", "Blue")][:3] == ("#0a2989", 101, 0), got
assert got[("PETG Matte", "Violet")][3] == 1.27, "Dichte aus Spoolman"
assert got[("PLA Silk", "Gilded Rose")][0] == "#ff9425", "Mehrfarben: erste Farbe"
assert ("PLA Basic", "Leer") not in got, "leere Spule legt keine Farbe an"
assert got[("PLA Basic", "Blue")][4] == 25, "Durchschnitt 20 und 30"
assert "PLA Basic" in ben.get("/new").data.decode(), "Freunde sehen die eigene Sorte"
# Umbenannt in Spoolman: dieselbe Farbe, kein Doppel; ein alter Auftrag behält seinen Text
blue = sql("SELECT id FROM colors WHERE spoolman_id = 101")[0][0]
r = ben.post("/orders", data={"url": "http://127.0.0.1/sm", "choice": f"c:{blue}"})
order29 = int(r.headers["Location"].rsplit("/", 1)[1])
shelf[0] = sm(101, "PLA Basic", "Ocean Blue", price=20)
shelf[1] = sm(101, "PLA Basic", "Ocean Blue", price=30)
admin.post("/settings/spoolman/import")
assert sql("SELECT id, name FROM colors WHERE spoolman_id = 101") == [(blue, "Ocean Blue")]
assert not sql("SELECT 1 FROM colors WHERE name = 'Blue'")
assert sql("SELECT color FROM links WHERE id = ?", order29) == [("Blue",)]
# Aus Spoolman ganz entfernt → ausgeblendet; kommt sie wieder, ist sie wieder da; Handarbeit bleibt immer sichtbar
del shelf[2]
admin.post("/settings/spoolman/import")
assert sql("SELECT empty FROM colors WHERE spoolman_id = 102") == [(1,)]
assert sql("SELECT empty FROM colors WHERE name = 'Handarbeit'") == [(0,)]
assert "Violet" not in ben.get("/new").data.decode()
shelf.append(sm(102, "PETG Matte", "Violet", density=1.27))
admin.post("/settings/spoolman/import")
assert sql("SELECT empty FROM colors WHERE spoolman_id = 102") == [(0,)]
# Preis: sinkt nur mit Haken; „nicht übernehmen“ lässt ihn stehen; unbekannte Strategie → 400
basic = sql("SELECT id FROM filaments WHERE name = 'PLA Basic'")[0][0]
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5", "price": "min"})
admin.post("/settings/spoolman/import")
assert sql("SELECT price_kg FROM filaments WHERE id = ?", basic)[0][0] == 25, "billiger ohne Haken: bleibt"
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5", "price": "min", "price_down": "1"})
admin.post("/settings/spoolman/import")
assert sql("SELECT price_kg FROM filaments WHERE id = ?", basic)[0][0] == 20, "mit Haken: sinkt"
shelf[0] = sm(101, "PLA Basic", "Ocean Blue", price=90)
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5", "price": "off", "price_down": "1"})
admin.post("/settings/spoolman/import")
assert sql("SELECT price_kg FROM filaments WHERE id = ?", basic)[0][0] == 20, "aus: unverändert"
assert admin.post("/settings/spoolman/sync-settings", data={"minutes": "5", "price": "teuer"}).status_code == 400
page = admin.get("/settings?tab=filamente").data.decode()
assert 'value="off" selected' in page and 'name="price_down" value="1" checked' in page
admin.post("/settings/spoolman/sync-settings", data={"minutes": "5"})
assert admin.post("/settings/spoolman", data={"spoolman_url": ""}).status_code == 302

# Mehrere Dateien beim Einreichen: jede wird geprüft; eine kaputte verwirft alle; Slicer fragt nach der Datei
many = lambda *names: [(io.BytesIO(CUBE), n) for n in names]  # noqa: E731
before = len(os.listdir(A.MODELS))
bad_files = many("a.stl") + [(io.BytesIO(b"kein stl"), "b.stl")]
assert ben.post("/orders", data={"model": bad_files, "choice": f"r:{pid}"}).status_code == 400
admin.post("/settings/bed", data={"bed_x": "256", "bed_y": "256", "bed_z": "200"})
too_big = {"model": many("a.stl", "b.stl"), "choice": f"r:{pid}", "dims_x": ["10", "999"], "dims_y": ["10", "999"], "dims_z": ["10", "999"]}
assert ben.post("/orders", data=too_big).status_code == 400, "zweite Datei zu groß"
assert len(os.listdir(A.MODELS)) == before, "nichts liegen geblieben"
r = ben.post("/orders", data={"model": many("a.stl", "b.stl"), "choice": f"r:{pid}"})
multi = int(r.headers["Location"].rsplit("/", 1)[1])
row = sql("SELECT file_name, size, volume FROM links WHERE id = ?", multi)[0]
assert row[0] == "a.stl" and row[1] == 2 * len(CUBE) and round(row[2], 3) == 2, tuple(row)
admin.post("/settings/slicers", data={"slicer": "orca"})
page = admin.get(f"/entry/{multi}").data.decode()
assert "Welche Datei soll geöffnet werden?" in page and page.count("orcaslicer://") == 2
assert anon.get(urlparse(unquote(page.split("orcaslicer://open?file=")[2].split('"')[0])).path).data == CUBE
# In der Werkstatt gelöschte Farben und Sorten bleiben beim Abgleich gelöscht.
review_spools = [
    {"material": "PC", "color_name": "Review Grün", "rgba": "118844FF", "label_weight": 1000,
     "weight_used": 950, "cost_per_kg": 21},
    {"material": "PVA", "color_name": "Review Natur", "rgba": "EEE8D5FF", "cost_per_kg": 33},
]
A.fetch_spools = lambda *_: review_spools
A.fetch_bambuddy_settings = lambda *_: ("EUR", 20)
assert admin.post("/settings/bambuddy/import").status_code == 200
review_color = sql("SELECT id FROM colors WHERE name = 'Review Grün'")[0][0]
review_material = sql("SELECT id FROM filaments WHERE name = 'PVA'")[0][0]
assert admin.post(f"/settings/colors/{review_color}/delete").status_code == 302
assert admin.post(f"/settings/filaments/{review_material}/delete").status_code == 302
review_spools[0]["color_name"] = "REVIEW GRÜN"
assert admin.post("/settings/bambuddy/import").status_code == 200
assert "review grün" not in ben.get("/new").data.decode().casefold()
assert not sql("SELECT id FROM filaments WHERE name = 'PVA'")
assert not sql("SELECT id FROM colors WHERE name = 'Review Natur'")

# Bewusstes Hinzufügen hebt die jeweilige Sperre wieder auf.
assert admin.post("/settings/filaments", data={"name": "PVA"}).status_code == 302
assert admin.post(f"/settings/filaments/{pc_id}/colors", data={"name": "Review Grün", "hex": "#118844"}).status_code == 302
assert admin.post("/settings/bambuddy/import").status_code == 200
assert sql("SELECT COUNT(*) FROM colors WHERE filament_id = ? AND name = 'Review Grün'", pc_id)[0][0] == 1
assert sql("SELECT price_kg FROM filaments WHERE name = 'PVA'")[0][0] == 33
assert sql("SELECT bambuddy_stock FROM colors WHERE name = 'Review Grün'")[0][0] == "low"

# Ohne Einstellungen bleiben Preise und zuletzt bekannter Mindestbestand erhalten.
def no_bambuddy_settings(*_):
    raise OSError("Forbidden")

A.fetch_bambuddy_settings = no_bambuddy_settings
review_spools[0]["cost_per_kg"] = 69
review_spools[1]["cost_per_kg"] = 98
review_spools.append({"material": "PC", "color_name": "Nur Vorrat", "rgba": "2000DDFF",
                      "label_weight": 1000, "weight_used": 980, "cost_per_kg": 99})
r = admin.post("/settings/bambuddy/import")
assert r.status_code == 200 and "Preise wurden beibehalten" in r.data.decode()
assert sql("SELECT price_kg FROM filaments WHERE name = 'PC'")[0][0] == 21
assert sql("SELECT price_kg FROM filaments WHERE name = 'PVA'")[0][0] == 33
assert sql("SELECT bambuddy_stock FROM colors WHERE name = 'Review Grün'")[0][0] == "low"
assert sql("SELECT bambuddy_stock FROM colors WHERE name = 'Nur Vorrat'")[0][0] == "available"
assert "Nur Vorrat" in ben.get("/new").data.decode()

# Ein unerwarteter Fehler wird protokolliert und beendet den Hintergrund-Thread nicht.
with (patch.object(A, "sync_bambuddy", side_effect=[RuntimeError("unerwartet"), None]) as sync,
      patch.object(A.time, "sleep", side_effect=[None, KeyboardInterrupt]),
      patch.object(A.app.logger, "exception") as log):
    try:
        A.run_bambuddy_sync()
    except KeyboardInterrupt:
        pass
    assert sync.call_count == 2 and log.call_count == 1
# Spoolman-Bestand bleibt bei einem Bambuddy-Abgleich in beiden Importreihenfolgen verfügbar.
shared_spools = [{"material": "PC", "color_name": "Bambuddy zuerst", "rgba": "AA11BBFF", "cost_per_kg": 50}]
A.fetch_spools = lambda *_: shared_spools
A.fetch_bambuddy_settings = lambda *_: ("EUR", 20)
assert admin.post("/settings/bambuddy/import").status_code == 200
sql("UPDATE filaments SET price_kg = 1000, bambuddy_price = 1, bambuddy_price_currency = 'PLN' WHERE name = 'PC'")
assert admin.post("/settings/spoolman", data={"spoolman_url": "http://spool.lan:7912"}).status_code == 302
A.fetch_spoolman = lambda *_: ([spool("Bambuddy zuerst", 400, 30, material="PC"),
                               spool("Spoolman zuerst", 500, material="PC")], "EUR")
assert admin.post("/settings/spoolman/import").status_code == 200
assert sql("SELECT price_kg, bambuddy_price, bambuddy_price_currency FROM filaments WHERE name = 'PC'")[0] == (30, 0, None)
shared_spools.append({"material": "PC", "color_name": "Spoolman zuerst", "rgba": "AA11BBFF"})
assert admin.post("/settings/bambuddy/import").status_code == 200
assert sql("SELECT price_kg FROM filaments WHERE name = 'PC'")[0][0] == 30
shared_spools.clear()
assert admin.post("/settings/bambuddy/import").status_code == 200
choices = ben.get("/new").data.decode()
assert "Bambuddy zuerst" in choices and "Spoolman zuerst" in choices
A.fetch_spoolman = lambda *_: ([spool("Bambuddy zuerst", None, material="PC")], "EUR")
assert admin.post("/settings/spoolman/import").status_code == 200
assert "Bambuddy zuerst" not in ben.get("/new").data.decode()
assert admin.post(f"/settings/filaments/{pc_id}/colors",
                  data={"name": "Bambuddy zuerst", "hex": "#112244"}).status_code == 302
A.fetch_spoolman = lambda *_: ([spool("Bambuddy zuerst", 400, material="PC")], "EUR")
assert admin.post("/settings/spoolman/import").status_code == 200
assert ben.get("/new").data.decode().count("Bambuddy zuerst") == 1

def disconnected_during_fetch(*_):
    assert admin.post("/settings/spoolman", data={"spoolman_url": ""}).status_code == 302
    return [spool("Vor Trennung", 400, material="PC")], "EUR"

A.fetch_spoolman = disconnected_during_fetch
assert admin.post("/settings/spoolman/import").status_code == 409
assert not sql("SELECT id FROM colors WHERE name = 'Vor Trennung' OR spoolman_has_stock")

# Nach einer Wiederherstellung darf ein alter Abruf die neue Datenbank nicht ändern.
def backed_up_during_fetch(*_):
    with A.WRITE, A.db() as con:
        A.put_setting(con, "session_epoch", "restore-during-fetch")
    return [{"material": "PC", "color_name": "Vor Wiederherstellung", "rgba": "AACCBBFF"}]

A.fetch_spools = backed_up_during_fetch
assert admin.post("/settings/bambuddy/import").status_code == 409
assert not sql("SELECT id FROM colors WHERE name = 'Vor Wiederherstellung'")

# Moonraker: Adresse nur für die Werkstatt, Start nur bei Status geplant, Freunde sehen das Formular nicht
assert anna.post("/settings/printer", data={"printer_url": "http://192.168.1.50:4408"}).status_code == 403
assert anna.post("/settings/printer/test").status_code == 403
assert admin.post("/settings/printer", data={"printer_url": "http://user:pw@192.168.1.50"}).status_code == 400
assert admin.post("/settings/printer", data={"printer_url": " http://192.168.1.50:4408/ ", "printer_key": "geheim"}).status_code == 302
page = admin.get("/settings?tab=drucker").data.decode()
assert "192.168.1.50:4408" in page and "gesetzt" in page and "Verbindung prüfen" in page
k2_id = anna_id
admin.post(f"/entry/{k2_id}/status", data={"status": "neu"})


def gcode_upload(name="teil.gcode", data=b"G1 X0\n"):
    return {"gcode": (io.BytesIO(data), name)}


assert anna.post(f"/entry/{k2_id}/print", data=gcode_upload(), content_type="multipart/form-data").status_code == 403
assert admin.post(f"/entry/{k2_id}/print", data=gcode_upload(), content_type="multipart/form-data").status_code == 400
assert "An den Drucker senden" not in admin.get(f"/entry/{k2_id}").data.decode()
admin.post(f"/entry/{k2_id}/status", data={"status": "geplant"})
assert admin.post(f"/entry/{k2_id}/print", data=gcode_upload("teil.stl", b"solid"),
                  content_type="multipart/form-data").status_code == 400
SLOTS = [{"slot": "1A", "type": "PLA", "name": "Gelb", "color": "#FFCC00", "color_raw": "#0ffcc00",
          "box": 1, "material": 0, "percent": 40},
         {"slot": "1D", "type": "PLA", "name": "Orange", "color": "#FF8800", "color_raw": "#0ff8800",
          "box": 1, "material": 3, "percent": 80}]
CFS = {"ok": True, "slots": SLOTS}


def gcode_form(name="teil.gcode", data=b"G1 X0\n", **fields):
    return {"gcode": (io.BytesIO(data), name), **fields}


with patch.object(A.moonraker, "upload", side_effect=A.moonraker.PrinterError("busy", "alt.gcode")), \
        patch.object(A.creality, "slots", return_value=SLOTS):
    refused = admin.post(f"/entry/{k2_id}/print", data=gcode_form(**{"slot-1": "1D"}),
                         content_type="multipart/form-data")
    assert refused.status_code == 400 and "alt.gcode" in refused.data.decode()
with patch.object(A.creality, "slots", return_value=SLOTS):
    missing = admin.post(f"/entry/{k2_id}/print", data=gcode_form(), content_type="multipart/form-data")
    assert missing.status_code == 400 and "CFS-Fach" in missing.data.decode()
    unknown = admin.post(f"/entry/{k2_id}/print", data=gcode_form(**{"slot-1": "9Z"}),
                         content_type="multipart/form-data")
    assert unknown.status_code == 400 and "9Z" in unknown.data.decode()
two = b"; filament_colour = #111111;#222222\n; filament_type = PLA;PETG\nT0\nT1\n"
with patch.object(A.creality, "slots", return_value=SLOTS):
    half = admin.post(f"/entry/{k2_id}/print", data=gcode_form(data=two, **{"slot-1": "1D"}),
                      content_type="multipart/form-data")
    assert half.status_code == 400 and "jede Farbe" in half.data.decode()
sent_files = []
def read_sent(_base, _key, _name, path):
    with open(path, "rb") as fh:
        sent_files.append(fh.read())
with patch.object(A.moonraker, "upload", side_effect=read_sent) as uploaded, patch.object(A.moonraker, "gcode_root",
        return_value="/mnt/UDISK/printer_data/gcodes"), \
        patch.object(A.creality, "slots", return_value=SLOTS) as listed, \
        patch.object(A.creality, "begin") as began, patch.object(A.moonraker, "cached_status", return_value={
            "configured": True, "ok": True, "state": "standby", "filename": "", "progress": 0, "percent": 0, "error": ""}), \
        patch.object(A.creality, "cached_slots", return_value=CFS):
    sent = admin.post(f"/entry/{k2_id}/print", data=gcode_form(**{"slot-1": "1D"}),
                      content_type="multipart/form-data")
    assert sent.status_code == 302 and sent.headers["Location"].endswith(f"/entry/{k2_id}?druck=gestartet")
    assert sql("SELECT print_slots FROM links WHERE id = ?", k2_id)[0][0] == "1=1D"
    assert uploaded.call_args[0][2] == f"auftrag-{k2_id}-teil.gcode"
    assert uploaded.call_args[0][1] == "geheim" and sent_files[-1] == b"G1 X0\n"
    assert not os.path.exists(uploaded.call_args[0][3]), "Zwischendatei nach dem Senden wieder weg"
    assert began.call_args[0][1] == f"/mnt/UDISK/printer_data/gcodes/auftrag-{k2_id}-teil.gcode"
    assert began.call_args[0][3] == {1: "1D"} and began.call_args[0][4]["1D"]["material"] == 3
    both = admin.post(f"/entry/{k2_id}/print", data=gcode_form(data=two, **{"slot-1": "1A", "slot-2": "1D"}),
                      content_type="multipart/form-data")
    assert both.status_code == 302 and began.call_args[0][3] == {1: "1A", 2: "1D"}
    assert sql("SELECT print_slots FROM links WHERE id = ?", k2_id)[0][0] == "1=1A,2=1D"
    holder = admin.post(f"/entry/{k2_id}/print", data=gcode_form(**{"slot-1": "ext"}),
                        content_type="multipart/form-data")
    assert holder.status_code == 302 and began.call_args[0][3] == {1: "ext"} and began.call_args[0][4] == {}
    assert sql("SELECT print_slots FROM links WHERE id = ?", k2_id)[0][0] == "1=ext"
    assert listed.call_count == 2
    assert sql("SELECT print_file FROM links WHERE id = ?", k2_id)[0][0] == f"auftrag-{k2_id}-teil.gcode"
    done = admin.get(f"/entry/{k2_id}?druck=gestartet").data.decode()
assert "Druck gestartet." in done and "An den Drucker senden" in done and "geplant" in done
assert "1D" in done and "Spulenhalter" in done and "Orange" in done
assert 'value="ext" selected' in done
assert "Drucker bereit." in done
assert "An den Drucker senden" not in anna.get(f"/entry/{k2_id}").data.decode()

# G-code-Dateien am Auftrag hinterlegen: nur die Werkstatt, mehrere je Auftrag, jede mit eigener Fachzuordnung
def gcode_files(*files):
    return {"gcode": [(io.BytesIO(data), name) for name, data in files]}


def gcode_rows():
    return sql("SELECT id, file, name, tools, slots, sent FROM gcodes WHERE link_id = ? ORDER BY id", k2_id)


assert anna.post(f"/entry/{k2_id}/gcode", data=gcode_upload(), content_type="multipart/form-data").status_code == 403
assert admin.get(f"/entry/{k2_id}/gcode/999").status_code == 404, "noch nichts hinterlegt"
assert admin.post(f"/entry/{k2_id}/gcode", data=gcode_upload("teil.stl", b"solid"),
                  content_type="multipart/form-data").status_code == 400
before = set(os.listdir(A.MODELS))
assert admin.post(f"/entry/{k2_id}/gcode", data=gcode_files(("gut.gcode", b"G1 X0\n"), ("leer.gcode", b"")),
                  content_type="multipart/form-data").status_code == 400
assert set(os.listdir(A.MODELS)) == before and gcode_rows() == [], "eine ungültige Datei: nichts bleibt liegen"
assert admin.post(f"/entry/{k2_id}/gcode", data=gcode_files(("zwei farben.gcode", two), ("platte 2.gcode", b"G1 X0\n")),
                  content_type="multipart/form-data").status_code == 302
rows = gcode_rows()
assert [r[2] for r in rows] == ["zwei farben.gcode", "platte 2.gcode"]
assert len(json.loads(rows[0][3])) == 2 and all(os.path.exists(os.path.join(A.MODELS, r[1])) for r in rows)
g1, g2 = rows[0][0], rows[1][0]
assert anna.get(f"/entry/{k2_id}/gcode/{g1}").status_code == 403
got = admin.get(f"/entry/{k2_id}/gcode/{g1}")
assert got.status_code == 200 and got.data == two and "zwei" in got.headers["Content-Disposition"]
got.close()   # Windows löscht keine offenen Dateien
with patch.object(A.moonraker, "cached_status", return_value={
        "configured": True, "ok": True, "state": "standby", "filename": "", "progress": 0, "percent": 0, "error": ""}),         patch.object(A.creality, "cached_slots", return_value=CFS):
    page = admin.get(f"/entry/{k2_id}").data.decode()
assert "zwei farben.gcode" in page and "platte 2.gcode" in page and "PETG" in page
assert page.count('name="gcode_id"') == 2 and page.count('name="slot-2"') == 1, "je Datei ein Formular mit ihren Werkzeugen"
assert "zwei farben.gcode" not in anna.get(f"/entry/{k2_id}").data.decode()
with patch.object(A.moonraker, "upload", side_effect=read_sent) as uploaded, patch.object(A.moonraker, "gcode_root",
        return_value="/mnt/UDISK/printer_data/gcodes"),         patch.object(A.creality, "slots", return_value=SLOTS), patch.object(A.creality, "begin") as began:
    sent = admin.post(f"/entry/{k2_id}/print", data={"gcode_id": g1, "slot-1": "1A", "slot-2": "1D"})
    assert sent.status_code == 302, sent.data[:300]
    assert sent_files[-1] == two and uploaded.call_args[0][2] == f"auftrag-{k2_id}-zwei_farben.gcode"
    assert began.call_args[0][3] == {1: "1A", 2: "1D"} and len(began.call_args[0][2]) == 2
    sent = admin.post(f"/entry/{k2_id}/print", data={"gcode_id": g2, "slot-1": "ext"})
    assert sent.status_code == 302 and uploaded.call_args[0][2] == f"auftrag-{k2_id}-platte_2.gcode"
    assert admin.post(f"/entry/{k2_id}/print", data={"gcode_id": 999, "slot-1": "1A"}).status_code == 404
rows = gcode_rows()
assert rows[0][4] == "1=1A,2=1D" and rows[1][4] == "1=ext" and rows[0][5] and rows[1][5], "Zuordnung je Datei gemerkt"
assert all(os.path.exists(os.path.join(A.MODELS, r[1])) for r in rows), "hinterlegte G-codes bleiben nach dem Senden"


# „Gedruckt“ je Datei: der Drucker hakt ab, von Hand zurücknehmen bleibt bestehen
def printed():
    return [r[0] for r in sql("SELECT printed FROM gcodes WHERE link_id = ? ORDER BY id", k2_id)]


def finished():
    state = {"configured": True, "ok": True, "state": "complete", "filename": f"auftrag-{k2_id}-platte_2.gcode",
             "progress": 1, "percent": 100, "error": ""}
    with patch.object(A.moonraker, "cached_status", return_value=state), patch.object(A.camera, "fetch", return_value=b""), \
            patch.object(A.creality, "videos", return_value=[]):
        A.capture_due()


saved_url = sql("SELECT value FROM settings WHERE key = 'printer_url'")
assert saved_url, "Drucker ist hinterlegt"
assert printed() == [None, None]
# Die Kamera liest den alten Stand, während die Werkstatt den Haken zurücknimmt.
real_gcodes_of = A.gcodes_of
def untick_after_read(con, link_id):
    found = real_gcodes_of(con, link_id)
    assert admin.post(f"/entry/{k2_id}/gcode/{g2}/printed", data={"done": "0"}).status_code == 302
    return found

with patch.object(A, "gcodes_of", side_effect=untick_after_read):
    finished()
if printed()[1] != "":
    race_failures.append("VULN-022: Zurücknahme während Kameraabfrage überschrieben")
sql("UPDATE gcodes SET printed = NULL WHERE id = ?", g2)
finished()
assert printed()[0] is None and printed()[1], "nur die fertig gemeldete Datei"
assert "1 von 2 gedruckt" in admin.get(f"/entry/{k2_id}").data.decode()
toggle = f"/entry/{k2_id}/gcode/{g2}/printed"
assert anna.post(toggle, data={"done": "1"}).status_code == 403
assert admin.post(toggle, data={"done": "0"}).status_code == 302
finished()
assert printed()[1] == "", "zurückgenommen bleibt zurückgenommen"
assert admin.post(f"/entry/{k2_id}/gcode/{g1}/printed", data={"done": "1"}).status_code == 302 and printed()[0]
assert admin.post(f"/entry/{k2_id}/gcode/999/printed", data={"done": "1"}).status_code == 404
with patch.object(A.moonraker, "cached_status", return_value={
        "configured": True, "ok": True, "state": "standby", "filename": "", "progress": 0, "percent": 0, "error": ""}),         patch.object(A.creality, "cached_slots", return_value=CFS):
    page = admin.get(f"/entry/{k2_id}").data.decode()
assert 'value="1D" data-color="#FF8800" selected' in page and page.count('value="ext" selected') >= 2, "Zuordnung je Datei vorausgewählt"
old_file = rows[1][1]
with patch.object(A.app.logger, "warning") as log:
    r = admin.post(f"/entry/{k2_id}/gcode", data=gcode_upload("platte 2.gcode", b"G1 X1\n"), content_type="multipart/form-data")
assert r.status_code == 302, (r.status_code, r.data[:400])
assert log.call_count == 1 and "ersetzt" in log.call_args[0][0] and old_file in log.call_args[0], "Ersetzen steht im Log"
rows = gcode_rows()
assert len(rows) == 2 and not os.path.exists(os.path.join(A.MODELS, old_file)), "gleicher Name ersetzt die alte Datei"
assert rows[1][4] == "1=ext", "ersetzte Datei behält ihre Fachzuordnung"
with patch.object(A, "MAX_GCODES", 2):
    assert admin.post(f"/entry/{k2_id}/gcode", data=gcode_upload("drei.gcode"),
                      content_type="multipart/form-data").status_code == 400
# Die relevanten Datenbankzugriffe müssen unter der Schreibsperre laufen.
real_db = A.db
sperren = {}
def db_mit_sperrenpruefung():
    con = real_db()
    def pruefen(sql_text):
        for befehl in ("SELECT name FROM gcodes", "INSERT INTO gcodes", "UPDATE links SET print_file"):
            if sql_text.startswith(befehl):
                sperren.setdefault(befehl, []).append(A.WRITE._is_owned())
    con.set_trace_callback(pruefen)
    return con

# Zwei Uploads erreichen die letzte freie Stelle zeitversetzt.
real_filaments = A.creality.filaments
inner_status = []
def upload_during_parse(data):
    if not inner_status:
        inner_status.append(None)
        inner_status[0] = admin.post(f"/entry/{k2_id}/gcode", data=gcode_upload("parallel.gcode"),
                                     content_type="multipart/form-data").status_code
    return real_filaments(data)

before = set(os.listdir(A.MODELS))
with patch.object(A, "db", side_effect=db_mit_sperrenpruefung), patch.object(A, "MAX_GCODES", 3), \
        patch.object(A.creality, "filaments", side_effect=upload_during_parse):
    outer = admin.post(f"/entry/{k2_id}/gcode", data=gcode_upload("langsam.gcode"), content_type="multipart/form-data")
assert sperren.get("SELECT name FROM gcodes") and all(sperren["SELECT name FROM gcodes"]), "VULN-028: Prüfung ohne Schreibsperre"
assert sperren.get("INSERT INTO gcodes") and all(sperren["INSERT INTO gcodes"]), "VULN-028: Einfügen ohne Schreibsperre"
if inner_status != [302] or outer.status_code != 400 or len(gcode_rows()) != 3:
    race_failures.append("VULN-028: parallele Uploads überschreiten das Limit")
for extra in gcode_rows()[2:]:
    assert admin.post(f"/entry/{k2_id}/gcode/{extra[0]}/delete").status_code == 302
if set(os.listdir(A.MODELS)) != before:
    race_failures.append("VULN-028: abgelehnter Upload hinterlässt eine Datei")
assert not race_failures, race_failures
with patch.object(A.app.logger, "warning") as log:
    assert anna.post(f"/entry/{k2_id}/gcode/{g1}/delete").status_code == 403
assert not log.called, "abgewiesenes Löschen steht nicht im Log"
for r in rows:
    with patch.object(A.app.logger, "warning") as log:
        assert admin.post(f"/entry/{k2_id}/gcode/{r[0]}/delete").status_code == 302
    assert log.call_count == 1 and "gelöscht" in log.call_args[0][0] and r[1] in log.call_args[0], "Löschen steht im Log"
    assert not os.path.exists(os.path.join(A.MODELS, r[1]))
assert gcode_rows() == []
assert admin.post(f"/entry/{k2_id}/print", data={"slot-1": "1A"}).status_code == 400, "ohne Datei und ohne Hinterlegtes"
sql("UPDATE links SET print_file = ?, print_slots = '1=ext' WHERE id = ?", f"auftrag-{k2_id}-teil.gcode", k2_id)   # Stand für die Kamera-Tests
with patch.object(A.moonraker, "cached_status", return_value={
        "configured": True, "ok": True, "state": "printing", "filename": "alt.gcode",
        "progress": 0.5, "percent": 50, "error": ""}):
    assert "alt.gcode" in admin.get("/").data.decode()
    assert "alt.gcode" not in anna.get("/").data.decode()
with patch.object(A.moonraker, "check", return_value={"version": "v0.9.0", "klippy": "ready"}):
    checked = admin.post("/settings/printer/test", data={"printer_url": "http://192.168.1.50:4408"})
    assert checked.status_code == 200 and "v0.9.0" in checked.data.decode()
with patch.object(A.moonraker, "check", side_effect=A.moonraker.PrinterError("offline")):
    down = admin.post("/settings/printer/test", data={"printer_url": "http://192.168.1.50:4408"})
    assert down.status_code == 502 and "nicht erreichbar" in down.data.decode()

# Kamera: Standbild nur bei complete und leerem Foto, Livebild nur für diesen Druck
JPEG = b"\xff\xd8\xff" + b"\0" * 12
job = f"auftrag-{k2_id}-teil.gcode"
assert admin.post("/settings/printer", data={"printer_url": "http://192.168.1.50:4408",
    "camera_url": "http://user:pw@192.168.1.5/bild"}).status_code == 400
assert admin.post("/settings/printer", data={"printer_url": "http://192.168.1.50:4408",
    "camera_url": "http://192.168.1.5:1984/api/frame.jpeg?src=k2"}).status_code == 302
assert "frame.jpeg?src=k2" in admin.get("/settings?tab=drucker").data.decode()


def printer(state, filename):
    return {"configured": True, "ok": True, "state": state, "filename": filename,
            "progress": 1, "percent": 100, "error": ""}


with patch.object(A.moonraker, "cached_status", return_value=printer("cancelled", job)), \
        patch.object(A.camera, "fetch", return_value=JPEG):
    A.capture_due()
assert sql("SELECT photo FROM links WHERE id = ?", k2_id)[0][0] is None
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.camera, "fetch", return_value=b"kein bild"), \
        patch.object(A.creality, "videos", return_value=[]):
    A.capture_due()
assert sql("SELECT photo FROM links WHERE id = ?", k2_id)[0][0] is None
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", "ordner/" + job)), \
        patch.object(A.camera, "fetch", return_value=JPEG), \
        patch.object(A.creality, "videos", return_value=[]):
    A.capture_due()
shot = sql("SELECT photo, status FROM links WHERE id = ?", k2_id)[0]
assert shot[1] == "geplant" and shot[0] and open(os.path.join(A.IMAGES, shot[0]), "rb").read() == JPEG
kept = shot[0]
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.camera, "fetch", return_value=JPEG + b"x"), \
        patch.object(A.creality, "videos", return_value=[]):
    A.capture_due()
assert sql("SELECT photo FROM links WHERE id = ?", k2_id)[0][0] == kept
login(anna, "anna", "annapasswort")
login(ben, "ben", "neuespasswort")
with patch.object(A.moonraker, "cached_status", return_value=printer("printing", job)), \
        patch.object(A.camera, "fetch", return_value=JPEG):
    assert admin.get(f"/entry/{k2_id}/camera").data == JPEG
    assert admin.get(f"/entry/{k2_id}/camera").headers["Cache-Control"] == "no-store"
    assert b'id="live"' in admin.get(f"/entry/{k2_id}").data
    assert b'id="live"' in anna.get(f"/entry/{k2_id}").data
    assert re.search(rb'<img id="live" [^>]*width="1280" height="720"', anna.get(f"/entry/{k2_id}").data)
    assert ben.get(f"/entry/{k2_id}/camera").status_code == 404
with patch.object(A.moonraker, "cached_status", return_value=printer("printing", "andere.gcode")), \
        patch.object(A.camera, "fetch", return_value=JPEG):
    assert anna.get(f"/entry/{k2_id}/camera").status_code == 404
    assert b'id="live"' not in anna.get(f"/entry/{k2_id}").data
def video_from(data):
    """Ersatz für creality.fetch_video: schreibt data nach path, None = Abruf scheitert."""
    def write(_host, _name, path):
        if data is None:
            return False
        with open(path, "wb") as fh:
            fh.write(data)
        return True
    return write


MP4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8
clip = {"gcodename": job, "videoname": "1796.mp4", "size": len(MP4), "starttime": 5}
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.camera, "fetch", return_value=JPEG), \
        patch.object(A.creality, "videos", return_value=[clip]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(MP4)):
    A.capture_due()
row = sql("SELECT photo, video, status FROM links WHERE id = ?", k2_id)[0]
assert row[0] == kept and row[2] == "geplant" and row[1] and row[1].endswith(".mp4")
assert open(os.path.join(A.IMAGES, row[1]), "rb").read() == MP4
video_name = row[1]
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.camera, "fetch", return_value=JPEG), \
        patch.object(A.creality, "videos", return_value=[clip]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(MP4 + b"x")):
    A.capture_due()
assert sql("SELECT video FROM links WHERE id = ?", k2_id)[0][0] == video_name
os.remove(os.path.join(A.IMAGES, video_name))
sql("UPDATE links SET video = NULL WHERE id = ?", k2_id)
with patch.object(A.moonraker, "cached_status", return_value=printer("cancelled", job)), \
        patch.object(A.creality, "videos", return_value=[clip]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(MP4)):
    A.capture_due()
assert sql("SELECT video FROM links WHERE id = ?", k2_id)[0][0] is None
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.creality, "videos", return_value=[clip]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(None)):
    A.capture_due()
assert sql("SELECT video FROM links WHERE id = ?", k2_id)[0][0] is None
assert not any(name.startswith(f"{k2_id}-zeitraffer-") for name in os.listdir(A.IMAGES))
assert admin.post("/settings/printer", data={"printer_url": "http://192.168.1.50:4408",
    "camera_url": ""}).status_code == 302
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.creality, "videos", return_value=[dict(clip, size=A.creality.MAX_VIDEO + 1)]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(MP4)) as too_big:
    A.capture_due()
assert too_big.call_count == 0 and sql("SELECT video FROM links WHERE id = ?", k2_id)[0][0] is None
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.creality, "videos", return_value=[clip]), \
        patch.object(A.creality, "fetch_video", side_effect=video_from(MP4)):
    A.capture_due()
video_name = sql("SELECT photo, video FROM links WHERE id = ?", k2_id)[0]
assert video_name[0] == kept and video_name[1]
video_name = video_name[1]
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.creality, "cached_slots", return_value={"ok": False, "slots": []}):
    page = admin.get(f"/entry/{k2_id}").data
    assert b"<video" in page and b"Zeitraffer" in page
    video_tag = page.split(b"<video")[1].split(b">")[0]
    assert b'width="1280" height="720"' in video_tag and f'poster="/img/{kept}"'.encode() in video_tag
    assert admin.get(f"/video/{video_name}").data == MP4
    assert anna.get(f"/video/{video_name}").data == MP4
    assert ben.get(f"/video/{video_name}").status_code == 404
# Drucker meldet weiter „fertig“: Ist alles da, wird nichts mehr geladen; fremde Drucke und nach CAPTURE_MAX auch nicht
admin.post("/settings/printer", data={"printer_url": "http://192.168.1.50:4408",
                                      "camera_url": "http://192.168.1.5:1984/api/frame.jpeg?src=k2"})
for state_file in (job, "fremd.gcode"):
    with patch.object(A.moonraker, "cached_status", return_value=printer("complete", state_file)), \
            patch.object(A.camera, "fetch") as cam, patch.object(A.creality, "videos") as vids:
        A.capture_due()
    assert cam.call_count == 0 and vids.call_count == 0, state_file
sql("UPDATE links SET video = NULL WHERE id = ?", k2_id)
A.CAPTURE_TRIES[job] = A.CAPTURE_MAX
with patch.object(A.moonraker, "cached_status", return_value=printer("complete", job)), \
        patch.object(A.creality, "videos") as vids:
    A.capture_due()
assert vids.call_count == 0, "nach der Obergrenze kein Abruf mehr"
sql("UPDATE links SET video = ? WHERE id = ?", video_name, k2_id)
os.environ["SMTP_HOST"] = "smtp.example.org"
mails = []
A.mail.send = A.mail.send_now = lambda m: mails.append(m)
anna.post("/me", data={"email": "anna@example.org"})
admin.post(f"/entry/{k2_id}/status", data={"status": "gedruckt"})
mail_photo = [p for p in mails[-1].iter_attachments()]
assert len(mail_photo) == 1 and mail_photo[0].get_content_type() == "image/jpeg"
del os.environ["SMTP_HOST"]
print("OK")

# CSRF: eingeloggt ohne Token → 400, mit Token aus der Seite → geht; Formulare und Meta-Tag tragen den Token
A.app.config["CSRF_OFF"] = False
import re  # noqa: E402
admin = client()
login_page = admin.get("/").get_data(as_text=True)
login_tok = re.search(r'name="_csrf" value="([^"]+)"', login_page)[1]
assert admin.post("/login", data={"name": "admin", "password": "adminpw", "_csrf": login_tok}).status_code == 302
page = admin.get("/users").get_data(as_text=True)
tok = re.search(r'name="_csrf" value="([^"]+)"', page)[1]
assert f'<meta name="csrf" content="{tok}">' in page
assert admin.post("/logout").status_code == 400
assert admin.post("/logout", headers={"X-CSRF": "falsch"}).status_code == 400
assert admin.post("/logout", data={"_csrf": tok}).status_code == 302
assert client().post("/login", data={"name": "admin", "password": "falsch"}).status_code == 400
print("CSRF ok")

# Eigene Aufträge ändern und löschen, solange „neu“ (CSRF-Prüfung für diesen Block wieder aus)
A.app.config["CSRF_OFF"] = True
ben, anna, admin = client(), client(), client()
login(ben, "ben", benpw); login(anna, "anna", "annapasswort"); login(admin, "admin", "adminpw")
A.mail.configured = lambda: False
r = ben.post("/orders", data={"url": "http://127.0.0.1/edit", "choice": f"r:{pid}",
                              "requestor_note": " Hinweis zum Link-Auftrag "})
eid = int(r.headers["Location"].rsplit("/", 1)[1])
assert sql("SELECT requestor_note FROM links WHERE id = ?", eid) == [("Hinweis zum Link-Auftrag",)]
assert "Auftrag ändern" in ben.get(f"/entry/{eid}").get_data(as_text=True)
assert "Auftrag ändern" not in admin.get(f"/entry/{eid}").get_data(as_text=True)
assert ben.post(f"/entry/{eid}/requestor_note",
                data={"requestor_note": "Bitte vor dem Wochenende."}).status_code == 302
assert sql("SELECT requestor_note FROM links WHERE id = ?", eid) == [("Bitte vor dem Wochenende.",)]
assert anna.post(f"/entry/{eid}/requestor_note", data={"requestor_note": "Fremd"}).status_code == 404
assert sql("SELECT requestor_note FROM links WHERE id = ?", eid) == [("Bitte vor dem Wochenende.",)]
assert ben.post(f"/entry/{eid}/requestor_note", data={"requestor_note": " \n "}).status_code == 302
assert sql("SELECT requestor_note FROM links WHERE id = ?", eid) == [(None,)]
assert ben.post(f"/entry/{eid}/edit", data={"title": " ", "qty": "2"}).status_code == 400
assert anna.post(f"/entry/{eid}/edit", data={"title": "Fremd", "qty": "2"}).status_code == 404
assert admin.post(f"/entry/{eid}/edit", data={"title": "Werkstatt", "qty": "2"}).status_code == 400
assert ben.post(f"/entry/{eid}/edit", data={"title": "Neuer Titel", "qty": "3"}).status_code == 302
assert sql("SELECT title, qty FROM links WHERE id = ?", eid) == [("Neuer Titel", 3)]
sql("UPDATE links SET price = 12 WHERE id = ?", eid)
assert ben.post(f"/entry/{eid}/edit", data={"title": "Mehr", "qty": "9"}).status_code == 400, "Preis steht: nicht still ändern"
assert "Auftrag ändern" not in ben.get(f"/entry/{eid}").get_data(as_text=True)
sql("UPDATE links SET price = NULL WHERE id = ?", eid)
admin.post(f"/entry/{eid}/status", data={"status": "geplant"})
assert ben.post(f"/entry/{eid}/edit", data={"title": "Zu spät", "qty": "1"}).status_code == 400
assert ben.post(f"/entry/{eid}/cancel").status_code == 400
r = ben.post("/orders", data={"model": (io.BytesIO(STL), "weg.stl"), "choice": f"r:{pid}"}, content_type="multipart/form-data")
did = int(r.headers["Location"].rsplit("/", 1)[1])
fname = sql("SELECT file FROM links WHERE id = ?", did)[0][0]
assert os.path.exists(os.path.join(A.MODELS, fname))
assert anna.post(f"/entry/{did}/cancel").status_code == 404
assert ben.post(f"/entry/{did}/cancel").status_code == 302
assert not sql("SELECT 1 FROM links WHERE id = ?", did) and not sql("SELECT 1 FROM parts WHERE link_id = ?", did)
assert not os.path.exists(os.path.join(A.MODELS, fname))
print("Ändern/Löschen ok")

# Issue #26: Werkstatt teilt einen selbst angelegten Auftrag einem Freund zu (Plan von elpatron68)
ben_uid = sql("SELECT id FROM users WHERE name = 'ben'")[0][0]
sql("INSERT INTO users (name, pw, active) VALUES ('weg26', 'x', 0)")
gone_uid = sql("SELECT id FROM users WHERE name = 'weg26'")[0][0]


def own_order(title):
    r = admin.post("/orders", data={"url": f"http://127.0.0.1/{title}", "choice": f"r:{pid}"})
    return int(r.headers["Location"].rsplit("/", 1)[1])


admin.post("/settings/pay", data={"pay_mode": "", "pay_markup": "30"})
a26 = own_order("zuteilen")
page = admin.get(f"/entry/{a26}").get_data(as_text=True)
assert "Zuteilen" in page and '<option value="ben">' in page and 'list="friend-names"' in page and "weg26" not in page
assert ben.post(f"/entry/{a26}/assign", data={"friend": "ben"}).status_code == 403
assert admin.post(f"/entry/{a26}/assign", data={"friend": ""}).status_code == 400
assert admin.post(f"/entry/{a26}/assign", data={"friend": "weg26"}).status_code == 400, "deaktiviert"
assert admin.post(f"/entry/{a26}/assign", data={"friend": "niemand"}).status_code == 400
os.environ["SMTP_HOST"] = "smtp.example.org"
A.mail.configured = lambda: True
mails, pushes = [], []
A.mail.send = A.mail.send_now = lambda m: mails.append(m)
real_ntfy = A.ntfy.send
A.ntfy.send = lambda *a: pushes.append(a)
ben.post("/me", data={"email": "ben@example.org"})
sql("UPDATE users SET mute = 0 WHERE id = ?", ben_uid)
sql("INSERT OR REPLACE INTO settings (key, value) VALUES ('max_open', '1')")   # Kontingent blockiert das Zuteilen nicht
assert admin.post(f"/entry/{a26}/assign", data={"friend": "ben"}).status_code == 302
assert sql("SELECT user_id FROM links WHERE id = ?", a26) == [(ben_uid,)]
assert len(mails) == 1 and mails[0]["To"] == "ben@example.org" and not pushes
assert "zugeordnet" in str(mails[0]["Subject"]) and f"/entry/{a26}" in mails[0].get_body(("plain",)).get_content()
assert admin.post(f"/entry/{a26}/assign", data={"friend": "ben"}).status_code == 409
sql("DELETE FROM settings WHERE key = 'max_open'")
page = admin.get(f"/entry/{a26}").get_data(as_text=True)
assert "Zuteilen" not in page and ">ben" in page
assert "Auftrag ändern" in ben.get(f"/entry/{a26}").get_data(as_text=True), "neu: der Freund darf ändern"
assert admin.post(f"/entry/{a26}/edit", data={"title": "Werkstatt", "qty": "1"}).status_code == 400
assert anna.post(f"/entry/{a26}/edit", data={"title": "Fremd", "qty": "1"}).status_code == 404
# pausierte Mails: keine Mail, Zuteilung bleibt
sql("UPDATE users SET mute = 1 WHERE id = ?", ben_uid)
m26 = own_order("still")
assert admin.post(f"/entry/{m26}/assign", data={"friend": " BEN "}).status_code == 302 and len(mails) == 1
sql("UPDATE users SET mute = 0 WHERE id = ?", ben_uid)
A.ntfy.send = real_ntfy
A.mail.configured = lambda: False
del os.environ["SMTP_HOST"]
# Guthaben: geplant und gedruckt werden beim Zuteilen abgebucht, neu und offenes Angebot nicht
admin.post("/settings/pay", data={"pay_mode": "credit", "pay_markup": "30"})
sql("UPDATE users SET prepay = 1 WHERE id = ?", ben_uid)
sql("INSERT INTO ledger (user_id, amount, note, at) VALUES (?, 100, 'Test', '2026-12-07')", ben_uid)
before = sql("SELECT SUM(amount) FROM ledger WHERE user_id = ?", ben_uid)[0][0]
orders = {}
for st in ("neu", "geplant", "gedruckt", "abgelehnt", "angebot"):
    oid = own_order(f"pay-{st}")
    sql("UPDATE links SET price = 4, status = ? WHERE id = ?", "geplant" if st == "angebot" else st, oid)
    if st == "angebot":
        sql("UPDATE links SET deal = 'offer' WHERE id = ?", oid)
    admin.post(f"/entry/{oid}/assign", data={"friend": "ben"})
    orders[st] = sql("SELECT paid FROM links WHERE id = ?", oid)[0][0]
assert orders == {"neu": 0, "geplant": 1, "gedruckt": 1, "abgelehnt": 0, "angebot": 0}, orders
assert sql("SELECT SUM(amount) FROM ledger WHERE user_id = ?", ben_uid)[0][0] == before - 8
# zu wenig Guthaben: gedruckt bleibt offen, ein späteres Aufladen bucht ihn nicht nach (nur „geplant“)
poor = own_order("arm")
sql("UPDATE links SET price = 500, status = 'gedruckt' WHERE id = ?", poor)
admin.post(f"/entry/{poor}/assign", data={"friend": "ben"})
assert sql("SELECT paid, status FROM links WHERE id = ?", poor) == [(0, "gedruckt")]
admin.post(f"/users/{ben_uid}/credit", data={"amount": "600"})
assert sql("SELECT paid FROM links WHERE id = ?", poor) == [(0,)], "Aufladen bucht fertige Aufträge nicht nach"
# Modus „Haken pro Auftrag“: nichts abgebucht, der Haken setzt paid
admin.post("/settings/pay", data={"pay_mode": "order", "pay_markup": "30"})
tick = own_order("haken")
sql("UPDATE links SET price = 4, status = 'geplant' WHERE id = ?", tick)
admin.post(f"/entry/{tick}/assign", data={"friend": "ben"})
assert sql("SELECT paid FROM links WHERE id = ?", tick) == [(0,)]
assert admin.post(f"/entry/{tick}/paid", data={"paid": "1"}).status_code == 302
assert sql("SELECT paid FROM links WHERE id = ?", tick) == [(1,)]
admin.post("/settings/pay", data={"pay_mode": "", "pay_markup": "30"})
sql("UPDATE users SET prepay = 0 WHERE id = ?", ben_uid)
print("Zuteilen ok")

# Demo-Modus: nur Aufträge bearbeiten, alles, was nach außen geht oder Einstellungen ändert, ist gesperrt
A.DEMO = True
try:
    for path in ("/settings/ntfy", "/settings/printer", "/settings/previews", "/settings/backup/download", "/me",
                 "/users/invite", "/forgot", "/settings/bambuddy/import", "/settings/legal"):
        assert admin.post(path, data={}).status_code == 403, path
    assert b"Demo" in admin.get("/").data
    assert admin.post("/orders", data={"url": "https://example.org/x"}).status_code == 400   # Link-Vorschau holt fremde Seiten
    assert admin.post("/settings/look", data={"design": "werkstatt"}).status_code != 403
    login_page = client().get("/")
    assert login_page.status_code == 200 and b"demo1234" in login_page.data and "Demo: Hier kannst" not in login_page.get_data(as_text=True)   # kein Hinweis im Anmelde-Layout
    os.environ["DEMO_LEGAL_URL"] = "https://example.org/ppi/"
    r = client().get("/impressum")
    assert (r.status_code, r.headers["Location"]) == (302, "https://example.org/ppi/impressum.php")
    assert client().get("/datenschutz").headers["Location"].endswith("/datenschutz.php")
finally:
    A.DEMO = False
    os.environ.pop("DEMO_LEGAL_URL", None)
assert client().get("/impressum").status_code == 200
assert admin.post("/settings/printer", data={}).status_code != 403
print("Demo-Modus ok")

# „So funktioniert's“, Begrüßung und Startkarte
guest = client()
page = guest.get("/hilfe").data.decode()
assert "PLA oder PETG?" in page and "tab=regeln" not in page
assert "PLA or PETG?" in guest.get("/hilfe", headers={"Accept-Language": "en"}).data.decode()
assert anna.post("/settings/help", data={"hello_text": "x"}).status_code == 403
std = A.i18n.help_template("de").replace("\n", "\r\n")
assert admin.post("/settings/help", data={"hello_text": "Hallo Nachbarn <b>", "help_text": std,
                                          "house_rules": "Abholung\r\nBei mir an der Tür."}).status_code == 302
assert sql("SELECT value FROM settings WHERE key = 'help_text'")[0][0] == "", "Standardtext bleibt übersetzbar"
assert "Hallo Nachbarn &lt;b&gt;" in client().get("/").data.decode()
assert "tab=regeln" in guest.get("/hilfe").data.decode()
page = guest.get("/hilfe?tab=regeln").data.decode()
assert "<h3>Abholung</h3>" in page and "Bei mir an der Tür." in page and "PLA oder PETG?" not in page
admin.post("/settings/help", data={"printer_text": "Mein Gerät\r\nEin K2.", "house_rules": "x"})
sql("INSERT INTO filaments (name) VALUES ('Testplast')")
fid = sql("SELECT id FROM filaments WHERE name = 'Testplast'")[0][0]
sql("INSERT INTO colors (filament_id, name, hex, empty) VALUES (?, 'Testgrün', '#00FF00', 0)", fid)
sql("INSERT INTO colors (filament_id, name, hex, empty) VALUES (?, 'Leerrot', '#FF0000', 1)", fid)
for c in (guest, admin):
    page = c.get("/hilfe?tab=drucker").data.decode()
    assert "Mein Gerät" in page and "Testgrün" in page and "Leerrot" not in page, "nur Vorrätiges"
assert guest.get("/hilfe?tab=quatsch").status_code == 200
assert A.spec_rows("Temperatur\nDüse: bis 300 °C\n\nhttps://e.org/x\n<b>: <i>") == [
    ("Temperatur", None), ("Düse", "bis 300 °C"), ("https://e.org/x", None), ("<b>", "<i>")]
admin.post("/settings/help", data={"printer_specs": "Düse: <i>0,4</i>", "house_rules": "x"})
page = guest.get("/hilfe?tab=drucker").data.decode()
assert '<th scope="row">Düse</th><td>&lt;i&gt;0,4&lt;/i&gt;</td>' in page and "Mein Gerät" not in page
admin.post("/settings/help", data={"printer_text": "Mein Gerät\r\nEin K2.", "house_rules": "x"})
sql("DELETE FROM colors WHERE filament_id = ?", fid)
sql("DELETE FROM filaments WHERE id = ?", fid)
admin.post("/settings/help", data={"help_text": "Nur mein Tipp"})
page = guest.get("/hilfe").data.decode()
assert "Nur mein Tipp" in page and "PLA oder PETG?" not in page
assert "Hallo Nachbarn" not in client().get("/").data.decode()
assert "Nur mein Tipp" in admin.get("/settings?tab=werkstatt&sub=hilfe").data.decode()
# zweite Reiterreihe: jeder Reiter zeigt nur seine Karten, Speichern führt zurück dorthin
for sub, here, not_here in (("allgemein", 'name="shop_name"', 'name="help_text"'), ("hilfe", 'name="help_text"', 'name="currency"'),
                            ("preise", 'name="currency"', 'name="backup"'), ("sicherung", 'name="backup"', 'name="shop_name"')):
    page = admin.get(f"/settings?tab=werkstatt&sub={sub}").data.decode()
    assert here in page and not_here not in page, sub
assert 'name="shop_name"' in admin.get("/settings?tab=werkstatt&sub=quatsch").data.decode()
assert admin.post("/settings/help", data={"help_text": "Nur mein Tipp"}).headers["Location"].endswith("tab=werkstatt&sub=hilfe#hilfe-texte")
admin.post("/users/invite")
neu = client()
neu.post(f"/invite/{token()}", data={"name": "neuling", "password": "neulingpasswort"})
assert "In drei Schritten zum ersten Druck" in neu.get("/").data.decode()
link = '<a href="https://example.org/a_(b)" target="_blank" rel="noopener noreferrer">'
assert str(A.links("Siehe [Meine <Seite>](https://example.org/a_(b)).")) == f"Siehe {link}Meine &lt;Seite&gt;</a>."
assert str(A.links("(https://example.org/a_(b)).")) == f"({link}https://example.org/a_(b)</a>)."
for bad in ("[x](javascript:alert(1))", "<a href=x>", 'https://e.org/"onmouseover="x'):
    html = str(A.links(bad))
    assert "javascript:alert" not in html.split("href=")[-1] or "<a" not in html, html
    assert "<a href=x" not in html and '"onmouseover="' not in html, html
admin.post("/settings/help", data={"hello_text": "Mehr: https://example.org/x.", "house_rules": "[Karte](https://example.org/k)"})
assert 'href="https://example.org/x"' in client().get("/").data.decode()
assert 'href="https://example.org/k"' in guest.get("/hilfe?tab=regeln").data.decode()
print("Hilfe ok")

farmer = client()
admin.post("/users/invite")
assert farmer.post(f"/invite/{token()}", data={"name": "farmer", "password": "farmerpasswort"}).status_code == 302
# SSO: Konto nur mit Einladung, Verknüpfen nur angemeldet, gesperrt bleibt draußen
assert client().get("/sso/login").status_code == 404, "ohne Einrichtung abgeschaltet"
assert "/sso/login" not in client().get("/").data.decode()
from flask import redirect as _redirect  # noqa: E402
A.OIDC_ISSUER, A.OIDC_NAME = "https://auth.example/", "Authentik"
who = {}


class FakeSSO:
    def authorize_redirect(self, url):
        assert url.endswith("/sso/callback")
        return _redirect("https://auth.example/authorize")

    def authorize_access_token(self):
        if not who:
            raise ValueError("bad state")
        return {"userinfo": dict(who)}


A.oauth = type("O", (), {"sso": FakeSSO()})()
A.FAILS.clear()


def sso(c, query=""):
    assert c.get("/sso/login" + query).status_code == 302
    return c.get("/sso/callback").status_code


assert "/sso/login" in client().get("/").data.decode()
assert sso(client()) == 403, "Antwort ohne gültigen state"
who.update(iss="https://auth.example/", sub="abc", preferred_username="Neu Er!")
assert sso(client()) == 403 and not sql("SELECT 1 FROM users WHERE name = 'NeuEr'"), "ohne Einladung kein Konto"
assert sso(client(), "?invite=falsch") == 403
admin.post("/users/invite")
once = token()
assert "/sso/login?invite=" in client().get(f"/invite/{once}").data.decode()
neu = client()
assert sso(neu, f"?invite={once}") == 302
assert neu.get("/me").status_code == 200 and sql("SELECT name FROM users WHERE oidc = 'https://auth.example/|abc'")[0][0] == "NeuEr"
again = client()
assert sso(again) == 302 and again.get("/me").status_code == 200, "zweite Anmeldung ohne Einladung"
A.FAILS.clear()
for _ in range(A.MAX_FAILS):
    assert client().get("/invite/zzzzz").status_code == 404
assert sso(client()) == 302, "Einladungsbremse sperrt bestehende SSO-Konten nicht"
who["sub"] = "rate-limit"
assert sso(client()) == 429, "Einladungsbremse gilt auch für neue SSO-Konten"
A.FAILS.clear()
who["sub"] = "zwei"
assert sso(client(), f"?invite={once}") == 403, "Einladung nur einmal"
assert farmer.get("/sso/login?link=1").status_code == 403, "ohne Marke kein Verknüpfen (fremde Seite)"
assert farmer.get("/sso/login?link=-").status_code == 403, "auch ohne gespeicherte Marke kein Ersatzwert"


def link(c):
    key = re.search(r"/sso/login\?link=([\w-]+)", c.get("/me").data.decode()).group(1)
    return sso(c, f"?link={key}")


assert link(farmer) == 302, "angemeldet verknüpfen"
assert sql("SELECT oidc FROM users WHERE name = 'farmer'")[0][0] == "https://auth.example/|zwei"
who["sub"] = "abc"
with farmer.session_transaction() as s:
    key = s["link_key"]
assert sso(farmer, f"?link={key}") == 403, "vorhandene Verknüpfung wird nicht ersetzt"
assert farmer.post("/me/sso/unlink").status_code == 302
assert sql("SELECT oidc FROM users WHERE name = 'farmer'")[0][0] is None
assert sso(farmer, f"?link={key}") == 403, "fremdes SSO-Konto nicht übernehmbar"
assert sso(client(), "?link=1") == 302, "unangemeldet ist link wirkungslos: normale Anmeldung"
sql("UPDATE users SET active = 0 WHERE oidc = 'https://auth.example/|abc'")
assert sso(client()) == 403, "gesperrt"
# OIDC-Einstellungen: Gruppen bestimmen die Rolle, die Einladung bleibt standardmäßig nötig.
with patch.object(A, "OIDC_GROUP_MAPPING", {"admin": ["farm-admins"], "user": ["farm-users", "friends"]}), \
     patch.object(A, "OIDC_AUTO_CREATE_USERS", True):
    who.update(sub="map-test", preferred_username="Mapped", groups="farm-admins")
    assert sso(client()) == 403, "Gruppen müssen eine Liste sein"
    who["groups"] = ["unrelated"]
    assert sso(client()) == 403
    assert not sql("SELECT 1 FROM users WHERE name = 'Mapped'")
    who["groups"] = ["friends"]
    mapped = client()
    assert sso(mapped, "?next=/me") == 302
    assert mapped.get("/me").status_code == 200 and mapped.get("/settings").status_code == 403
    who["groups"] = ["farm-users", "farm-admins"]
    workshop = client()
    assert sso(workshop) == 302 and workshop.get("/settings").status_code == 200
    assert len(sql("SELECT id FROM users WHERE name = 'Mapped'")) == 1
    mapped_uid = sql("SELECT id FROM users WHERE name = 'Mapped'")[0][0]
    sql("UPDATE users SET active = 0 WHERE id = ?", mapped_uid)
    assert workshop.get("/settings").headers["Location"].startswith("/?next=")
    assert sso(client()) == 403, "auch Admin-Gruppen schalten kein gesperrtes Konto frei"
    sql("UPDATE users SET active = 1 WHERE id = ?", mapped_uid)
    who["groups"] = ["farm-users"]
    assert sso(workshop) == 302 and workshop.get("/settings").status_code == 403
    who["groups"] = ["farm-admins"]
    assert sso(workshop) == 302 and workshop.get("/settings").status_code == 200
    who["groups"] = []
    assert sso(workshop) == 403
    assert workshop.get("/settings").headers["Location"].startswith("/?next=")

with patch.object(A, "OIDC_GROUP_MAPPING", {}), patch.object(A, "OIDC_AUTO_CREATE_USERS", True):
    who.update(sub="empty-map", groups=["farm-admins"])
    assert sso(client()) == 403, "eine leere Gruppenzuordnung erlaubt keine Anmeldung"
    assert not sql("SELECT 1 FROM users WHERE oidc = 'https://auth.example/|empty-map'")

who.update(sub="auto-test", preferred_username="Created")
with patch.object(A, "OIDC_AUTO_CREATE_USERS", True):
    automatic = client()
    assert sso(automatic) == 302 and automatic.get("/me").status_code == 200
    assert automatic.get("/settings").status_code == 403

admin.post("/users/invite")
oidc_only_invite = token()
local_session = client()
assert login(local_session, "admin", "adminpw").status_code == 302
with patch.object(A, "LOCAL_LOGIN", False), patch.object(A, "OIDC_AUTOLOGIN", True):
    start = client()
    assert local_session.get("/settings").headers["Location"].startswith("/?next=")
    assert start.get("/?next=/me").headers["Location"] == "/sso/login?next=/me"
    assert start.get("/?autologin=0").status_code == 200
    assert b'action="/login"' not in start.get("/?autologin=0").data
    assert login(start, "admin", "adminpw").status_code == 403
    assert start.get("/forgot").status_code == start.post("/reset/invalid").status_code == 403
    assert start.post(f"/invite/{oidc_only_invite}", data={"name": "NoLocal", "password": "password"}).status_code == 403
    assert b'name="password"' not in start.get(f"/invite/{oidc_only_invite}").data
    assert b"/sso/login?invite=" in start.get(f"/invite/{oidc_only_invite}").data
    who.update(sub="only-test", preferred_username="OIDCOnly")
    assert start.get(f"/sso/login?invite={oidc_only_invite}&next=/me").status_code == 302
    assert start.get("/sso/callback").headers["Location"] == "/me"
    assert start.get("/me").status_code == 200
    assert start.post("/me/sso/unlink").status_code == 403
    drop = start.post("/logout")
    assert start.get(drop.headers["Location"]).status_code == 200
    assert start.get("/sso/login?next=//example.org").status_code == 302
    assert start.get("/sso/callback").headers["Location"] == "/"
    who.clear()
    assert start.get("/sso/login").status_code == 302
    assert start.get("/sso/callback").status_code == 403, "Fehlerseite ohne erneute automatische Weiterleitung"
# Startprüfung: nur OIDC ohne admin-Gruppe würde die Werkstatt aussperren
import subprocess, sys  # noqa: E401,E402
lock = dict(os.environ, OIDC_ISSUER="https://auth.example/", LOCAL_LOGIN="false")
run = lambda env: subprocess.run([sys.executable, "-c", "import app"], env=env, capture_output=True, text=True)
assert "admin-Gruppe" in run(lock).stderr
assert run(dict(lock, OIDC_GROUP_MAPPING='{"admin": ["farm-admins"]}')).returncode == 0
A.OIDC_ISSUER = ""
A.FAILS.clear()

print("SSO ok")




def audit_order(user_id=None):
    with A.db() as con:
        return con.execute("INSERT INTO links (title, url, status, created, user_id) VALUES (?, ?, ?, ?, ?)",
                           ("Audit", "https://example.invalid", "neu", "2026-01-01", user_id)).lastrowid


def audit_upload(link_id, field, filename, data):
    boundary = "AuditBoundary"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; "
            f"filename*=UTF-8''{filename}\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()
    return admin.post(f"/entry/{link_id}/{field}", data=body,
                      content_type=f"multipart/form-data; boundary={boundary}")


def test_audit_image_paths():
    outside = os.path.join(tmp, "audit-outside.png")
    with open(outside, "wb") as f:
        f.write(b"sicher")
    with A.db() as con:
        uid = con.execute("INSERT INTO users (name, pw) VALUES (?, ?)",
                          ("audit-freund", A.generate_password_hash("auditpass"))).lastrowid
    friend = client()
    assert login(friend, "audit-freund", "auditpass").status_code == 302
    oid = audit_order(uid)
    with A.db() as con:
        con.execute("UPDATE links SET image = ?, photo = ?, video = ? WHERE id = ?",
                    ("../audit-outside.png", outside, "../audit-outside.png", oid))
    assert friend.post(f"/entry/{oid}/cancel").status_code == 302
    assert os.path.exists(outside)


def test_audit_ntfy_token():
    assert A.ntfy.auth_header("tk_a\r\nb") == "Bearer tk_ab"
    assert A.ntfy.auth_header("\r\n") is None
    assert A.ntfy.auth_header("user:pa\nss") == "Basic " + base64.b64encode(b"user:pass").decode()


def test_audit_gcode_paths():
    oid = audit_order()
    outside = os.path.join(tmp, "audit-outside.gcode")
    with open(outside, "wb") as f:
        f.write(b"G28\n")
    for name in (outside, "../audit-outside.gcode"):
        with A.db() as con:
            gid = con.execute("INSERT INTO gcodes (link_id, file, name, tools) VALUES (?, ?, ?, ?)",
                              (oid, name, "audit.gcode", "[]")).lastrowid
        assert admin.post(f"/entry/{oid}/gcode/{gid}/delete").status_code == 302
        assert os.path.exists(outside)
    inside = os.path.join(A.MODELS, "audit-normal.gcode")
    with open(inside, "wb") as f:
        f.write(b"G28\n")
    with A.db() as con:
        gid = con.execute("INSERT INTO gcodes (link_id, file, name, tools) VALUES (?, ?, ?, ?)",
                          (oid, "audit-normal.gcode", "audit.gcode", "[]")).lastrowid
    assert admin.post(f"/entry/{oid}/gcode/{gid}/delete").status_code == 302
    assert not os.path.exists(inside)


def test_audit_gcode_name():
    oid = audit_order()
    assert audit_upload(oid, "gcode", "a%0Ab.gcode", b"G28\n").status_code == 302
    with A.db() as con:
        row = con.execute("SELECT id, name FROM gcodes WHERE link_id = ?", (oid,)).fetchone()
    assert row["name"] == "a b.gcode"
    assert admin.get(f"/entry/{oid}/gcode/{row['id']}").status_code == 200


def test_audit_model_name():
    oid = audit_order()
    assert audit_upload(oid, "model", "a%0Ab.stl", STL).status_code == 302
    with A.db() as con:
        row = con.execute("SELECT id, file_name FROM parts WHERE link_id = ?", (oid,)).fetchone()
    assert row["file_name"] == "a b.stl"
    assert admin.get(f"/models/{oid}/file?download=1&part={row['id']}").status_code == 200


test_audit_image_paths()
test_audit_ntfy_token()
test_audit_gcode_paths()
test_audit_gcode_name()
test_audit_model_name()


def test_review_model_name():
    with A.db() as con:
        fid = con.execute("INSERT INTO filaments (name) VALUES (?)", ("Dateinamen-Filament",)).lastrowid
    boundary = "ReviewBoundary"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"; "
            "filename*=UTF-8''Schl%C3%BCsselanh%C3%A4nger%0A%20v2.stl\r\n"
            "Content-Type: application/octet-stream\r\n\r\n").encode()
    body += STL + (f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"choice\"\r\n\r\n"
                   f"r:{fid}\r\n--{boundary}--\r\n").encode()
    r = admin.post("/orders", data=body, content_type=f"multipart/form-data; boundary={boundary}")
    assert r.status_code == 302
    oid = int(r.headers["Location"].rsplit("/", 1)[1])
    with A.db() as con:
        row = con.execute("SELECT title, file_name FROM links WHERE id = ?", (oid,)).fetchone()
    assert row["file_name"] == "Schlüsselanhänger v2.stl"
    assert row["title"] == "Schlüsselanhänger v2"
    response = admin.get(f"/models/{oid}/file?download=1")
    assert response.status_code == 200 and "filename*=UTF-8''" in response.headers["Content-Disposition"]


def test_review_old_model_name():
    oid = audit_order()
    assert audit_upload(oid, "model", "alt.stl", STL).status_code == 302
    with A.db() as con:
        con.execute("UPDATE parts SET file_name = ? WHERE link_id = ?", ("alt\nmodell.stl", oid))
    r = admin.get(f"/models/{oid}/file?download=1")
    assert r.status_code == 200 and "alt modell.stl" in r.headers["Content-Disposition"]


def test_review_old_gcode_name():
    oid = audit_order()
    assert audit_upload(oid, "gcode", "alt.gcode", b"G28\n").status_code == 302
    with A.db() as con:
        con.execute("UPDATE gcodes SET name = ? WHERE link_id = ?", ("alt\nmodell.gcode", oid))
        gid = con.execute("SELECT id FROM gcodes WHERE link_id = ?", (oid,)).fetchone()[0]
    r = admin.get(f"/entry/{oid}/gcode/{gid}")
    assert r.status_code == 200 and "alt modell.gcode" in r.headers["Content-Disposition"]


def test_review_part_path():
    oid = audit_order()
    outside = os.path.join(tmp, "review-outside.stl")
    with open(outside, "wb") as f:
        f.write(STL)
    with A.db() as con:
        part = con.execute("INSERT INTO parts (link_id, file, file_name) VALUES (?, ?, ?)",
                           (oid, outside, "teil.stl")).lastrowid
    assert admin.post(f"/entry/{oid}/parts/{part}/delete").status_code == 302
    assert os.path.exists(outside)


def test_requestor_note_migration():
    with tempfile.TemporaryDirectory() as directory:
        db_path = os.path.join(directory, "legacy.db")
        old = sqlite3.connect(db_path)   # with-Block schließt nicht; sonst hält Windows die Datei fest
        old.execute("CREATE TABLE links (id INTEGER PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL)")
        old.execute("INSERT INTO links (title, url) VALUES (?, ?)", ("Alter Auftrag", ""))
        old.commit(); old.close()
        with patch.object(A, "DB", db_path):
            con = A.db()
            try:
                columns = {row["name"] for row in con.execute("PRAGMA table_info(links)")}
                row = con.execute("SELECT title, requestor_note FROM links WHERE id = 1").fetchone()
                assert "requestor_note" in columns
                assert row["title"] == "Alter Auftrag" and row["requestor_note"] is None
            finally:
                con.close()


def test_usage_migration():
    with tempfile.TemporaryDirectory() as directory:
        db_path = os.path.join(directory, "legacy.db")
        old = sqlite3.connect(db_path)   # Stand 1.20: usage ohne failed und at
        old.execute("CREATE TABLE usage (id INTEGER PRIMARY KEY, link_id INTEGER NOT NULL, filament TEXT NOT NULL, "
                    "color TEXT, grams REAL NOT NULL)")
        old.execute("INSERT INTO usage (link_id, filament, color, grams) VALUES (1, 'PLA', 'Rot', 12.5)")
        old.commit(); old.close()
        with patch.object(A, "DB", db_path):
            con = A.db()
            try:
                row = con.execute("SELECT grams, failed, at FROM usage").fetchone()
                assert row["grams"] == 12.5 and row["failed"] == 0 and row["at"] is None
                assert [u["grams"] for u in A.usage_of(con, 1)] == [12.5]
            finally:
                con.close()


def test_review_gcode_dot_paths():
    oid = audit_order()
    for name in (".", ".."):
        with A.db() as con:
            gid = con.execute("INSERT INTO gcodes (link_id, file, name, tools) VALUES (?, ?, ?, ?)",
                              (oid, name, "alt.gcode", "[]")).lastrowid
        assert admin.post(f"/entry/{oid}/gcode/{gid}/delete").status_code == 302


def test_review_resubmit_path():
    oid = audit_order()
    outside = os.path.join(tmp, "review-outside.png")
    with open(outside, "wb") as f:
        f.write(b"sicher")
    with A.db() as con:
        con.execute("UPDATE links SET status = ?, reason = ?, image = ? WHERE id = ?",
                    ("abgelehnt", A.NO_FILAMENT, "../review-outside.png", oid))
        fid = con.execute("INSERT INTO filaments (name) VALUES (?)", ("Audit-Filament",)).lastrowid
    r = admin.post(f"/entry/{oid}/resubmit", data={"choice": f"r:{fid}"})
    assert r.status_code == 302 and os.path.exists(outside)
    new_id = int(r.headers["Location"].rsplit("/", 1)[1])
    with A.db() as con:
        assert con.execute("SELECT image FROM links WHERE id = ?", (new_id,)).fetchone()[0] is None


test_review_model_name()
test_review_old_model_name()
test_review_old_gcode_name()
test_review_part_path()
test_review_gcode_dot_paths()
test_review_resubmit_path()
test_requestor_note_migration()
test_usage_migration()


def test_web_push():
    """Push im Browser: Anmelden, Zustellung an Freund und Werkstatt, Pause, abgelaufene Geräte, Rechte."""
    import threading as _th
    from cryptography.hazmat.primitives.asymmetric import ec as _ec
    W = A.webpush
    ben, admin = globals()["ben"], globals()["admin"]

    def device(n):
        return {"endpoint": f"https://fcm.googleapis.com/fcm/send/geraet{n}",
                "keys": {"p256dh": W.b64e(W._public(_ec.generate_private_key(_ec.SECP256R1()))), "auth": W.b64e(bytes(range(16)))}}

    later = []

    class Sync:   # Der Versand im Hintergrund läuft hier erst nach der Anfrage (wie im echten Betrieb: die Anfrage ist dann fertig)
        def __init__(self, target, args=(), daemon=None):
            self.target, self.args = target, args

        def start(self):
            later.append((self.target, self.args))

    class Flush:   # Client, der nach jeder Anfrage den wartenden Versand ausführt
        def __init__(self, c):
            self.c = c

        def post(self, *a, **k):
            r = self.c.post(*a, **k)
            while later:
                t, args = later.pop(0)
                t(*args)
            return r

    sent, dead = [], set()
    fake = lambda key, subject, sub, payload: sent.append((sub["endpoint"], payload, subject)) or (410 if sub["endpoint"] in dead else 201)
    ben_dev, shop_dev = device(1), device(2)
    post = lambda c, url, body: c.post(url, json=body)
    assert client().get("/sw.js").mimetype == "text/javascript" and b"showNotification" in client().get("/sw.js").data
    assert post(client(), "/push/subscribe", ben_dev).status_code == 403, "ohne Anmeldung nicht"
    for bad in ({**ben_dev, "endpoint": "http://fcm.googleapis.com/x"}, {**ben_dev, "endpoint": "https://192.168.1.5/x"},
                {**ben_dev, "keys": {"p256dh": "abc", "auth": "abc"}}, {"endpoint": 5}, {}):
        assert post(ben, "/push/subscribe", bad).status_code == 400, bad
    assert ben.post("/push/subscribe", data="kein json", content_type="application/json").status_code == 400
    with patch.dict(A.app.config, CSRF_OFF=False):
        assert ben.post("/push/subscribe", json=ben_dev).status_code == 400, "ohne Token"
    assert post(ben, "/push/subscribe", ben_dev).status_code == 200 and post(admin, "/push/subscribe", shop_dev).status_code == 200
    key = ben.get("/push/key").get_json()["key"]
    assert key == W.public_key(A.vapid_key(con)) and key == admin.get("/push/key").get_json()["key"]
    raw = con.execute("SELECT value FROM settings WHERE key = 'secret:VAPID_KEY'").fetchone()[0]
    assert raw and W.b64e(A.vapid_key(con)) not in raw, "Absenderschlüssel nur verschlüsselt"
    assert post(ben, "/push/check", ben_dev).get_json() == {"on": True} and post(admin, "/push/check", ben_dev).get_json() == {"on": False}
    assert con.execute("SELECT user_id IS NULL FROM push_subs WHERE endpoint = ?", (shop_dev["endpoint"],)).fetchone()[0] == 1

    with patch.object(W, "send", fake), patch.object(_th, "Thread", Sync):
        ben, admin = Flush(ben), Flush(admin)
        ben.post("/me", data={"level": "all"})
        admin.post(f"/entry/{w_id}/status", data={"status": "neu"})
        sent.clear()
        admin.post(f"/entry/{w_id}/status", data={"status": "geplant"})
        assert [s[0] for s in sent] == [ben_dev["endpoint"]] and "Geplant" in sent[0][1]["title"]
        assert sent[0][1]["url"].endswith(f"/entry/{w_id}") and sent[0][2].startswith("http"), "Link und Absenderadresse"
        sent.clear()
        admin.post(f"/entry/{w_id}/comment", data={"text": "Push-Frage"})
        assert len(sent) == 1 and "Push-Frage" in sent[0][1]["body"]
        # Stufe und Pause des Freunden gelten auch für Push
        sent.clear()
        ben.post("/me", data={"level": "messages"})
        admin.post(f"/entry/{w_id}/status", data={"status": "gedruckt"})
        assert not sent, "Stufe messages"
        ben.post("/me", data={"level": "all", "mute": "1"})
        admin.post(f"/entry/{w_id}/comment", data={"text": "still"})
        assert not sent, "pausiert"
        ben.post("/me", data={"level": "all"})
        # Werkstatt: Kommentar des Freundes geht nur an das Gerät der Werkstatt
        ben.post(f"/entry/{k_id}/comment", data={"text": "Push-Antwort"})
        assert [s[0] for s in sent] == [shop_dev["endpoint"]] and "Push-Antwort" in sent[0][1]["body"]
        assert ben.post("/settings/push", data={"mute": "1"}).status_code == 403
        assert admin.post("/settings/push", data={"mute": "1"}).headers["Location"].endswith("tab=meldungen#webpush")
        sent.clear()
        ben.post(f"/entry/{k_id}/comment", data={"text": "wieder"})
        assert not sent, "Werkstatt pausiert"
        admin.post("/settings/push", data={})
        # Testnachrichten
        sent.clear()
        r = ben.post("/me/push/test")
        assert r.status_code == 200 and "Testnachricht ist raus." in r.data.decode() and len(sent) == 1
        r = admin.post("/settings/push/test")
        assert r.status_code == 200 and "Testnachricht ist raus." in r.data.decode() and sent[-1][0] == shop_dev["endpoint"]
        # Abgelaufenes Gerät (410) wird entfernt, die Werkstatt bleibt
        dead.add(ben_dev["endpoint"])
        admin.post(f"/entry/{w_id}/comment", data={"text": "weg"})
        assert post(ben, "/push/check", ben_dev).get_json() == {"on": False}
        assert post(admin, "/push/check", shop_dev).get_json() == {"on": True}
    # Abmelden: nur das eigene Gerät
    post(ben, "/push/subscribe", ben_dev)
    post(ben, "/push/unsubscribe", shop_dev)
    assert post(admin, "/push/check", shop_dev).get_json() == {"on": True}, "fremdes Gerät bleibt"
    post(ben, "/push/unsubscribe", ben_dev)
    assert post(ben, "/push/check", ben_dev).get_json() == {"on": False}
    # höchstens 10 Geräte je Konto
    for n in range(12):
        post(ben, "/push/subscribe", device(10 + n))
    assert con.execute("SELECT COUNT(*) FROM push_subs WHERE user_id IS NOT NULL").fetchone()[0] <= 10
    # neuer Schlüssel (z. B. nach neuem SECRET_KEY): alte Geräte müssen neu anmelden
    with A.db() as c2:
        c2.execute("UPDATE settings SET value = 'kaputt' WHERE key = 'secret:VAPID_KEY'")
        A.vapid_key(c2, create=True)
        assert c2.execute("SELECT COUNT(*) FROM push_subs").fetchone()[0] == 0


test_web_push()


def test_web_push_fork_migration():
    """Fork-Installationen vor 1.19.0: alte Tabelle (id, label, created) und PEM-Schlüssel werden übernommen,
    die Geräte bleiben angemeldet und behalten denselben Absenderschlüssel."""
    from cryptography.hazmat.primitives.asymmetric import ec as _ec
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
    W = A.webpush
    key = _ec.generate_private_key(_ec.SECP256R1())
    pem = key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
    with A.db() as c:
        c.execute("DROP TABLE push_subs")
        c.execute("CREATE TABLE push_subs (id INTEGER PRIMARY KEY, user_id INTEGER, endpoint TEXT NOT NULL UNIQUE, "
                  "p256dh TEXT NOT NULL, auth TEXT NOT NULL, label TEXT, created TEXT NOT NULL)")
        c.execute("INSERT INTO push_subs (user_id, endpoint, p256dh, auth, label, created) VALUES "
                  "(NULL, 'https://fcm.googleapis.com/fcm/send/alt', 'pk', 'au', 'Chrome · Android', '2026-12-10T10:00:00')")
        A.put_secret(c, "VAPID_KEY", pem)
    with A.db() as c:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(push_subs)")]
        assert cols == ["endpoint", "user_id", "p256dh", "auth"], cols
        assert [tuple(r) for r in c.execute("SELECT * FROM push_subs")] == [("https://fcm.googleapis.com/fcm/send/alt", None, "pk", "au")]
        raw = A.vapid_key(c)
        assert raw == key.private_numbers().private_value.to_bytes(32, "big"), "derselbe Schlüssel"
        assert not A.secret_state(c, "VAPID_KEY")[0].startswith("-----"), "einmal umgeschrieben"
        assert A.vapid_key(c) == raw and W.public_key(raw)
        c.execute("INSERT INTO push_subs (endpoint, user_id, p256dh, auth) VALUES ('https://fcm.googleapis.com/x', 1, 'a', 'b')")


test_web_push_fork_migration()


def test_api_token():
    """Schnittstelle /api/v1: Token, Berechtigung, Status und gemessener Verbrauch."""
    with patch.dict(A.app.config, CSRF_OFF=False):   # die API braucht keinen CSRF-Token, die Oberfläche schon
        page = admin.get("/settings?tab=verbindungen").get_data(as_text=True)
        csrf = re.search(r'name="_csrf" value="([^"]+)"', page)[1]
        r = admin.post("/settings/api", data={"name": "Skript", "scope": "orders:write", "_csrf": csrf})
        assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
        token = re.search(r"ppp_[A-Za-z0-9_-]{43}", r.get_data(as_text=True))[0]
        assert token not in admin.get("/settings?tab=verbindungen").get_data(as_text=True), "Token nur einmal sichtbar"
        with A.db() as con:
            row = con.execute("SELECT * FROM api_tokens WHERE name = 'Skript'").fetchone()
        assert token not in tuple(row) and row["hash"] == A.token_hash(token) and row["scopes"] == "orders:write"
        assert admin.post("/settings/api", data={"name": "", "scope": "orders:write", "_csrf": csrf}).status_code == 400
        assert ben.post("/settings/api", data={"name": "x", "scope": "orders:write"}).status_code in (400, 403)

        with A.db() as con:
            con.execute("INSERT OR IGNORE INTO filaments (name, density, price_kg) VALUES ('APIPLA', 1.24, 20)")
        oid = audit_order()
        with A.db() as con:
            con.execute("UPDATE links SET volume = 10000, qty = 1, filament = 'APIPLA', print_file = 'api-teil.gcode', "
                        "status = 'geplant' WHERE id = ?", (oid,))
        anon = client()
        auth = {"Authorization": "Bearer " + token}
        body = {"status": "gedruckt", "used": [{"filament": "APIPLA", "color": "Schwarz", "grams": 30},
                                               {"filament": "apipla", "color": "Weiß", "grams": 12.5}]}
        url = f"/api/v1/orders/{oid}/status"
        # ohne Token, falscher Token, Sitzung allein: nichts geht
        for c, headers in ((anon, {}), (anon, {"Authorization": "Bearer ppp_falsch"}), (admin, {}),
                           (anon, {"Authorization": "Basic " + token})):
            r = c.post(url, json=body, headers=headers)
            assert r.status_code == 401 and r.get_json()["error"], (c, headers)
        assert A.db().execute("SELECT status FROM links WHERE id = ?", (oid,)).fetchone()[0] == "geplant"
        # richtiger Aufruf
        r = anon.post(url, json=body, headers=auth)
        assert r.status_code == 200 and r.get_json()["status"] == "gedruckt", r.get_data(as_text=True)
        assert [u["grams"] for u in r.get_json()["used"]] == [30, 12.5]
        with A.db() as con:
            assert con.execute("SELECT status FROM links WHERE id = ?", (oid,)).fetchone()[0] == "gedruckt"
            assert con.execute("SELECT last_used FROM api_tokens WHERE id = ?", (row["id"],)).fetchone()[0]
            grams, eur = A.estimate(con, con.execute("SELECT * FROM links WHERE id = ?", (oid,)).fetchone())
            logged = con.execute("SELECT COUNT(*) FROM status_log WHERE link_id = ?", (oid,)).fetchone()[0]
        assert grams == 42.5 and abs(eur - 0.85) < 1e-9, "echte Gramm mal Preis pro kg statt Schätzung"
        # derselbe Aufruf zweimal ändert nichts; neuer Verbrauch ersetzt den alten
        assert anon.post(url, json=body, headers=auth).status_code == 200
        with A.db() as con:
            assert con.execute("SELECT COUNT(*) FROM usage WHERE link_id = ?", (oid,)).fetchone()[0] == 2
            assert con.execute("SELECT COUNT(*) FROM status_log WHERE link_id = ?", (oid,)).fetchone()[0] == logged
        assert anon.post(url, json={"status": "gedruckt", "used": [{"filament": "APIPLA", "grams": 40}]}, headers=auth).status_code == 200
        with A.db() as con:
            assert [r[0] for r in con.execute("SELECT grams FROM usage WHERE link_id = ?", (oid,))] == [40]
        page = admin.get(f"/entry/{oid}").get_data(as_text=True)
        assert "Kosten (gemessen)" in page and "APIPLA" in page
        with A.app.test_request_context("/"), A.db() as con:
            mail_msg = A.status_mail(con, con.execute("SELECT * FROM links WHERE id = ?", (oid,)).fetchone(), "x@example.org", "de")
            assert "gemessen" in mail_msg.get_body(("plain",)).get_content()
        # Auftrag per Dateiname: genau ein geplanter Treffer
        o2, o3 = audit_order(), audit_order()
        with A.db() as con:
            con.execute("UPDATE links SET status = 'geplant', print_file = 'zwei.gcode' WHERE id IN (?, ?)", (o2, o3))
        r = anon.post("/api/v1/orders/status", json={"file": "zwei.gcode", "status": "gedruckt"}, headers=auth)
        assert r.status_code == 409
        assert anon.post("/api/v1/orders/status", json={"file": "gibt-es-nicht.gcode", "status": "gedruckt"}, headers=auth).status_code == 404
        with A.db() as con:
            con.execute("UPDATE links SET print_file = 'drei.gcode' WHERE id = ?", (o3,))
        r = anon.post("/api/v1/orders/status", json={"file": "drei.gcode", "status": "gedruckt"}, headers=auth)
        assert r.status_code == 200 and r.get_json()["id"] == o3 and r.get_json()["used"] == []
        assert anon.post("/api/v1/orders/status", json={"status": "gedruckt"}, headers=auth).status_code == 400
        # Eingaben prüfen
        for bad in ({"status": "abgelehnt"}, {"status": "zugestellt"}, {"status": "gedruckt", "used": "viel"},
                    {"status": "gedruckt", "used": [{"filament": "PLA", "grams": -1}]},
                    {"status": "gedruckt", "used": [{"filament": "PLA", "grams": True}]},
                    {"status": "gedruckt", "used": [{"filament": "PLA", "grams": "5"}]},
                    {"status": "gedruckt", "used": [{"grams": 5}]},
                    {"status": "gedruckt", "used": [{"filament": "PLA", "grams": 1}] * 21}, [1, 2]):
            assert anon.post(url, json=bad, headers=auth).status_code == 400, bad
        assert anon.post(url, data="kein json", headers=auth).status_code == 400
        assert anon.post("/api/v1/orders/999999/status", json=body, headers=auth).status_code == 404
        assert anon.get(url, headers=auth).status_code == 405 and anon.get(url, headers=auth).get_json()["error"]
        # abgelehnte Aufträge bleiben unberührt
        with A.db() as con:
            con.execute("UPDATE links SET status = 'abgelehnt' WHERE id = ?", (o2,))
        assert anon.post(f"/api/v1/orders/{o2}/status", json=body, headers=auth).status_code == 409
        # Token ohne Berechtigung, dann widerrufen
        with A.db() as con:
            con.execute("INSERT INTO api_tokens (name, hash, scopes, created) VALUES ('leer', ?, '', 'heute')", (A.token_hash("ppp_leer"),))
        assert anon.post(url, json=body, headers={"Authorization": "Bearer ppp_leer"}).status_code == 403
        assert admin.post(f"/settings/api/{row['id']}/revoke", data={"_csrf": csrf}).status_code == 302
        assert anon.post(url, json=body, headers=auth).status_code == 401
        assert ben.post(f"/settings/api/{row['id']}/revoke", data={}).status_code in (400, 403)
    # Demo: Schnittstelle gesperrt
    with patch.object(A, "DEMO", True):
        assert anon.post(url, json=body, headers=auth).status_code == 403


test_api_token()
print("API ok")


def api_token(scopes, name="t"):
    """Token direkt in der Datenbank anlegen (ohne Oberfläche); gibt den Klartext zurück."""
    token = "ppp_" + A.secrets.token_urlsafe(32)
    with A.db() as con:
        con.execute("INSERT INTO api_tokens (name, hash, scopes, created) VALUES (?, ?, ?, 'heute')",
                    (name, A.token_hash(token), scopes))
    return {"Authorization": "Bearer " + token}


def test_api_read():
    """Aufträge und Verbrauch lesen: nur mit orders:read, ohne E-Mail und interne Notiz."""
    anon = client()
    reader, writer = api_token("orders:read"), api_token("orders:write")
    with A.db() as con:
        uid = con.execute("SELECT id FROM users WHERE name = 'ben'").fetchone()[0]
        con.execute("UPDATE users SET email = 'ben-geheim@example.org' WHERE id = ?", (uid,))
    o1, o2 = audit_order(uid), audit_order()
    with A.db() as con:
        con.execute("UPDATE links SET status = 'geplant', filament = 'PLA', color = 'Rot', qty = 3, note = 'INTERN-GEHEIM', "
                    "requestor_note = 'Bitte bunt', print_file = 'lesen.gcode' WHERE id = ?", (o1,))
        con.execute("INSERT INTO usage (link_id, filament, color, grams) VALUES (?, 'PLA', 'Rot', 12.5)", (o1,))
    assert anon.get("/api/v1/orders").status_code == 401
    assert anon.get("/api/v1/orders", headers=writer).status_code == 403, "ohne orders:read kein Lesen"
    assert admin.get("/api/v1/orders").status_code == 401, "Sitzung zählt nicht"
    r = anon.get(f"/api/v1/orders/{o1}", headers=reader)
    j = r.get_json()
    assert r.status_code == 200 and j["id"] == o1 and j["status"] == "geplant" and j["user"] == "ben" and j["qty"] == 3
    assert j["filament"] == "PLA" and j["color"] == "Rot" and j["note"] == "Bitte bunt" and j["print_file"] == "lesen.gcode"
    assert j["used"] == [{"filament": "PLA", "color": "Rot", "grams": 12.5}]
    raw = r.get_data(as_text=True)
    assert "INTERN-GEHEIM" not in raw and "ben-geheim" not in raw
    assert anon.get("/api/v1/orders/999999", headers=reader).status_code == 404
    assert anon.get(f"/api/v1/orders/{o2}", headers=reader).get_json()["user"] is None
    # Liste: Filter, Seiten
    r = anon.get("/api/v1/orders?status=geplant&limit=200", headers=reader)
    ids = [o["id"] for o in r.get_json()["orders"]]
    assert o1 in ids and o2 not in ids and ids == sorted(ids)
    page = anon.get(f"/api/v1/orders?after={o1 - 1}&limit=1", headers=reader).get_json()["orders"]
    assert [o["id"] for o in page] == [o1]
    for bad in ("status=egal", "limit=0", "limit=201", "limit=x", "after=-1"):
        assert anon.get("/api/v1/orders?" + bad, headers=reader).status_code == 400, bad
    assert anon.post("/api/v1/orders", json={}, headers=reader).status_code == 403, "Lesen allein darf nichts anlegen"
    with A.db() as con:
        con.execute("UPDATE users SET email = NULL WHERE id = ?", (uid,))


test_api_read()
print("API read ok")


def test_api_print_state():
    """Druckstand (druckt/fehlgeschlagen) und Fehldrucke: Verbrauch zählt für Statistik und API, nie für den Freund."""
    anon = client()
    auth = api_token("orders:read orders:write")
    with A.db() as con:
        uid = con.execute("SELECT id FROM users WHERE name = 'ben'").fetchone()[0]
        con.execute("INSERT OR IGNORE INTO filaments (name, density, price_kg) VALUES ('APIPLA', 1.24, 20)")
    oid = audit_order(uid)
    url = f"/api/v1/orders/{oid}/status"
    # aus „neu“ wird durch „druckt“ geplant; der Hauptstatus bleibt danach „geplant“
    r = anon.post(url, json={"status": "druckt"}, headers=auth)
    j = r.get_json()
    assert r.status_code == 200 and j["status"] == "geplant" and j["print_state"] == "druckt" and j["print_state_at"], j
    assert "Druck läuft seit" in ben.get(f"/entry/{oid}").get_data(as_text=True)
    assert anon.post(url, json={"status": "druckt", "used": [{"filament": "APIPLA", "grams": 1}]}, headers=auth).status_code == 400
    # Fehldruck: Verbrauch wird gemerkt, der Freund zahlt ihn nicht, die Werkstatt wird benachrichtigt
    with patch.object(A, "notify_workshop") as told:
        r = anon.post(url, json={"status": "fehlgeschlagen", "reason": "Spaghetti",
                                 "used": [{"filament": "APIPLA", "color": "Rot", "grams": 20}]}, headers=auth)
        assert r.status_code == 200 and told.called and told.call_args.args[3] == "Spaghetti"
    j = r.get_json()
    assert j["status"] == "geplant" and j["print_state"] == "fehlgeschlagen" and j["print_note"] == "Spaghetti"
    assert j["used"] == [] and [w["grams"] for w in j["wasted"]] == [20]
    assert anon.post(url, json={"status": "fehlgeschlagen", "reason": "Spaghetti", "used": [{"filament": "APIPLA", "grams": 5}]}, headers=auth).status_code == 200
    page_f, page_a = ben.get(f"/entry/{oid}").get_data(as_text=True), admin.get(f"/entry/{oid}").get_data(as_text=True)
    assert "Letzter Druck fehlgeschlagen" in page_f and "Spaghetti" not in page_f and "Fehldrucke" not in page_f
    assert "Spaghetti" in page_a and "Fehldrucke (nicht berechnet)" in page_a and "25 g" in page_a
    with A.db() as con:
        e = con.execute("SELECT * FROM links WHERE id = ?", (oid,)).fetchone()
        assert A.estimate(con, e) is None or A.estimate(con, e)[0] != 25, "Fehldruck fließt nicht in die Schätzung"
    # fertig: Druckstand weg, Verbrauch zählt, Fehldrucke bleiben getrennt
    r = anon.post(url, json={"status": "gedruckt", "used": [{"filament": "APIPLA", "color": "Rot", "grams": 30}]}, headers=auth)
    j = r.get_json()
    assert r.status_code == 200 and j["status"] == "gedruckt" and j["print_state"] is None and j["print_note"] is None
    assert [u["grams"] for u in j["used"]] == [30] and [w["grams"] for w in j["wasted"]] == [20, 5]
    with A.db() as con:
        e = con.execute("SELECT * FROM links WHERE id = ?", (oid,)).fetchone()
        assert A.estimate(con, e)[0] == 30 and abs(A.estimate(con, e)[1] - 0.6) < 1e-9, "berechnet wird nur der gute Druck"
    for st in ("druckt", "fehlgeschlagen"):
        assert anon.post(url, json={"status": st}, headers=auth).status_code == 409
    assert "Fehldrucke" not in ben.get(f"/entry/{oid}").get_data(as_text=True)
    # Verbrauchsliste für andere Programme
    r = anon.get("/api/v1/usage?limit=500", headers=auth)
    mine = [u for u in r.get_json()["usage"] if u["order_id"] == oid]
    assert [(u["grams"], u["failed"]) for u in mine] == [(20, True), (5, True), (30, False)], mine
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", u["at"]) for u in mine)
    first = r.get_json()["usage"][0]["id"]
    assert [u["id"] for u in anon.get(f"/api/v1/usage?after={first}&limit=1", headers=auth).get_json()["usage"]] != [first]
    for bad in ("limit=0", "limit=501", "after=x"):
        assert anon.get("/api/v1/usage?" + bad, headers=auth).status_code == 400
    assert anon.get("/api/v1/usage", headers=api_token("orders:write")).status_code == 403
    assert "Fehldrucke (nicht berechnet)" in admin.get("/stats").get_data(as_text=True)
    # Wechsel des Status in der Oberfläche löscht einen alten Druckstand
    o2 = audit_order(uid)
    anon.post(f"/api/v1/orders/{o2}/status", json={"status": "druckt"}, headers=auth)
    admin.post(f"/entry/{o2}/status?status=abgelehnt", data={"reason": "Filament nicht vorrätig"})
    with A.db() as con:
        assert con.execute("SELECT print_state FROM links WHERE id = ?", (o2,)).fetchone()[0] is None


test_api_print_state()
print("API print state ok")


def test_webhook():
    """Webhooks: Einstellung, Vormerken, Signatur, Wiederholung, Aufgeben."""
    anon = client()
    sent = []
    assert ben.post("/settings/webhook", data={"webhook_url": "http://hook.invalid/x"}).status_code in (400, 403)
    assert admin.post("/settings/webhook", data={"webhook_url": "ftp://hook.invalid/x"}).status_code == 400
    assert admin.post("/settings/webhook", data={"webhook_url": "http://user:pw@hook.invalid/x"}).status_code == 400
    r = admin.post("/settings/webhook", data={"webhook_url": "http://hook.invalid/x",
                                              "event": ["order.created", "order.status", "order.unsinn"]})
    page = r.get_data(as_text=True)
    assert r.headers["Cache-Control"] == "no-store"
    secret = re.search(r"Neues Geheimnis, jetzt kopieren[^<]*<br><code[^>]*>([^<]+)</code>", page)[1]
    with A.db() as con:
        assert A.secret_state(con, "WEBHOOK_SECRET")[0] == secret and secret not in str(dict(con.execute("SELECT * FROM settings WHERE key = 'webhook_url'").fetchone()))
        assert A.text_setting(con, "webhook_events") == "order.created order.status"
    assert secret not in admin.get("/settings?tab=verbindungen").get_data(as_text=True), "Geheimnis nur einmal sichtbar"
    # Ereignisse landen in der Warteschlange, nur die angehakten
    r = ben.post("/orders", data={"model": (io.BytesIO(CUBE), "hook.stl"), "choice": f"r:{pid}"}, content_type="multipart/form-data")
    oid = int(r.headers["Location"].rsplit("/", 1)[1])
    ben.post(f"/entry/{oid}/comment", data={"text": "Nicht abonniert"})
    admin.post(f"/entry/{oid}/status?status=geplant")
    with A.db() as con:
        rows = con.execute("SELECT * FROM webhook_queue ORDER BY id").fetchall()
    assert [r["event"] for r in rows] == ["order.created", "order.status"], [r["event"] for r in rows]
    body = A.json.loads(rows[1]["body"])
    assert body["event"] == "order.status" and body["order"]["id"] == oid and body["order"]["status"] == "geplant"
    assert body["order"]["user"] == "ben" and "ben-geheim" not in rows[1]["body"] and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", body["at"])
    # Zustellung mit Signatur
    seen = []
    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return b""
    def fake_open(req, timeout):
        seen.append(req); return Resp()
    with patch.object(A.ntfy, "_open", fake_open):
        assert A.webhook_run_once() == 2
    req = seen[1]
    stamp, sig = req.get_header("X-ppp-timestamp"), req.get_header("X-ppp-signature")
    want = A.hmac.new(secret.encode(), f"{stamp}.".encode() + req.data, A.hashlib.sha256).hexdigest()
    assert sig == "sha256=" + want and req.get_header("X-ppp-event") == "order.status" and req.full_url == "http://hook.invalid/x"
    with A.db() as con:
        assert [r["state"] for r in con.execute("SELECT state FROM webhook_queue")] == ["sent", "sent"]
    with patch.object(A.ntfy, "_open", fake_open):
        assert A.webhook_run_once() == 0
    # Fehlschlag: später wieder, nach den letzten Versuchen aufgeben
    ben.post(f"/entry/{oid}/comment", data={"text": "x"})
    admin.post("/settings/webhook", data={"webhook_url": "http://hook.invalid/x", "event": ["order.comment", "order.print_state"]})
    ben.post(f"/entry/{oid}/comment", data={"text": "Mit Kommentar"})
    with A.db() as con:
        row = con.execute("SELECT * FROM webhook_queue WHERE state = 'open'").fetchone()
    assert A.json.loads(row["body"])["comment"] == {"by": "ben", "text": "Mit Kommentar"}
    def boom(req, timeout):
        raise A.URLError("Verbindung abgelehnt")
    with patch.object(A.ntfy, "_open", boom):
        assert A.webhook_run_once() == 1
        with A.db() as con:
            row = con.execute("SELECT * FROM webhook_queue WHERE state = 'open'").fetchone()
            assert row["tries"] == 1 and row["error"] == "Verbindung abgelehnt" and row["next_at"] > A.time.time() + 20
        assert A.webhook_run_once() == 0, "noch nicht fällig"
        for _i in range(len(A.WEBHOOK_DELAYS)):
            with A.db() as con:
                con.execute("UPDATE webhook_queue SET next_at = 0 WHERE state = 'open'")
            A.webhook_run_once()
    with A.db() as con:
        assert con.execute("SELECT state, tries FROM webhook_queue WHERE id = ?", (row["id"],)).fetchone()[:] == ("dead", len(A.WEBHOOK_DELAYS) + 1)
    # Testnachricht, neues Geheimnis, Adresse leeren
    with patch.object(A.ntfy, "_open", fake_open):
        assert admin.post("/settings/webhook/test").status_code == 200
    assert seen[-1].get_header("X-ppp-event") == "ping"
    with patch.object(A.ntfy, "_open", boom):
        r = admin.post("/settings/webhook/test")
        assert r.status_code == 502 and "Verbindung abgelehnt" in r.get_data(as_text=True)
    r = admin.post("/settings/webhook/secret")
    assert re.search(r"<code[^>]*>([^<]+)</code>", r.get_data(as_text=True))[1] != secret and r.headers["Cache-Control"] == "no-store"
    assert ben.post("/settings/webhook/secret").status_code in (400, 403) and ben.post("/settings/webhook/test").status_code in (400, 403)
    ben.post(f"/entry/{oid}/comment", data={"text": "wieder offen"})
    admin.post("/settings/webhook", data={"webhook_url": ""})
    with A.db() as con:
        assert con.execute("SELECT COUNT(*) FROM webhook_queue WHERE state = 'open'").fetchone()[0] == 0
    assert admin.post("/settings/webhook/test").status_code == 400
    # Schnittstelle: Druckstand wird gemeldet
    admin.post("/settings/webhook", data={"webhook_url": "http://hook.invalid/x", "event": "order.print_state"})
    auth = api_token("orders:write")
    anon.post(f"/api/v1/orders/{oid}/status", json={"status": "druckt"}, headers=auth)
    with A.db() as con:
        row = con.execute("SELECT * FROM webhook_queue WHERE state = 'open'").fetchone()
        assert A.json.loads(row["body"])["order"]["print_state"] == "druckt"
        put = A.put_setting; put(con, "webhook_url", ""); con.execute("DELETE FROM webhook_queue")


test_webhook()
print("Webhook ok")


def test_api_create_order():
    """Aufträge per API anlegen: Link oder Platzhalter, für einen Freund oder die Werkstatt, mit denselben Regeln wie das Formular."""
    anon = client()
    maker, reader = api_token("orders:create orders:read"), api_token("orders:read")
    with A.db() as con:
        col = con.execute("SELECT c.name, c.hex, f.name AS f FROM colors c JOIN filaments f ON f.id = c.filament_id "
                          "WHERE c.empty = 0 AND c.bambuddy_stock IS NULL LIMIT 1").fetchone()
    fname = col["f"]
    assert anon.post("/api/v1/orders", json={"title": "x"}).status_code == 401
    assert anon.post("/api/v1/orders", json={"title": "x", "filament": fname}, headers=reader).status_code == 403
    assert admin.post("/api/v1/orders", json={"title": "x"}).status_code == 401, "Sitzung zählt nicht"
    with patch.object(A.mail, "configured", return_value=False), patch.object(A, "notify_workshop") as told:
        # Link für einen Freund
        r = anon.post("/api/v1/orders", json={"url": "http://127.0.0.1/modell", "title": "Per API", "filament": fname,
                                              "color": col["name"], "qty": 2, "requestor_note": "Vom Bot", "user": "Ben"}, headers=maker)
        j = r.get_json()
        assert r.status_code == 201, r.get_data(as_text=True)
        assert j["status"] == "neu" and j["user"] == "ben" and j["title"] == "Per API" and j["qty"] == 2
        assert j["filament"] == fname and j["color"] == col["name"] and j["note"] == "Vom Bot" and j["url"] == "http://127.0.0.1/modell"
        assert told.called, "die Werkstatt wird benachrichtigt"
        with A.db() as con:
            row = con.execute("SELECT * FROM links WHERE id = ?", (j["id"],)).fetchone()
            assert row["color_hex"] == col["hex"] and row["user_id"] == con.execute("SELECT id FROM users WHERE name = 'ben'").fetchone()[0]
        assert "Per API" in ben.get(f"/entry/{j['id']}").get_data(as_text=True)
        assert anon.get(f"/api/v1/orders/{j['id']}", headers=reader).get_json()["id"] == j["id"]
        # Platzhalter ohne Link, ohne Farbe = die Werkstatt wählt; ohne Freund gehört er der Werkstatt
        told.reset_mock()
        r = anon.post("/api/v1/orders", json={"title": "Platzhalter", "filament": fname}, headers=maker)
        p = r.get_json()
        assert r.status_code == 201 and p["url"] is None and p["user"] is None and p["color"] == A.RANDOM and not told.called
        page = admin.get(f"/entry/{p['id']}").get_data(as_text=True)
        assert "Platzhalter" in page and admin.get("/").status_code == 200
        q = anon.post("/api/v1/orders", json={"title": "Für Ben", "filament": fname, "user": "ben"}, headers=maker).get_json()
        assert ben.get("/").status_code == 200 and "Für Ben" in ben.get("/").get_data(as_text=True)
        assert ben.get(f"/entry/{q['id']}").status_code == 200
    # Eingaben prüfen
    for bad, code in (({}, 400), ({"title": "x", "filament": fname, "user": "gibtsnicht"}, 404),
                      ({"title": "x", "filament": fname, "user": 5}, 400), ({"filament": fname}, 400),
                      ({"title": "x", "filament": "Unsinn"}, 400), ({"title": "x"}, 400),
                      ({"title": "x", "filament": fname, "color": "Gibtsnicht"}, 400),
                      ({"title": "x", "filament": fname, "qty": 0}, 400), ({"title": "x", "filament": fname, "qty": "2"}, 400),
                      ({"title": "x", "filament": fname, "qty": True}, 400), ({"title": "x", "filament": fname, "qty": 9999}, 400),
                      ({"url": "javascript:alert(1)", "filament": fname}, 400), ({"url": "ftp://x.de/a", "filament": fname}, 400)):
        assert anon.post("/api/v1/orders", json=bad, headers=maker).status_code == code, bad
    assert anon.post("/api/v1/orders", data="kein json", headers=maker).status_code == 400
    # gesperrter Freund
    with A.db() as con:
        con.execute("UPDATE users SET active = 0 WHERE name = 'anna'")
    assert anon.post("/api/v1/orders", json={"title": "x", "filament": fname, "user": "anna"}, headers=maker).status_code == 404
    with A.db() as con:
        con.execute("UPDATE users SET active = 1 WHERE name = 'anna'")
    # Kontingent des Freundes gilt auch hier
    with A.db() as con:
        old = con.execute("SELECT value FROM settings WHERE key = 'max_open'").fetchone()
        A.put_setting(con, "max_open", "1")
        n = con.execute("SELECT COUNT(*) FROM links WHERE user_id = (SELECT id FROM users WHERE name = 'anna') AND status IN ('neu', 'geplant')").fetchone()[0]
    r = anon.post("/api/v1/orders", json={"title": "Kontingent", "filament": fname, "user": "anna"}, headers=maker)
    r2 = anon.post("/api/v1/orders", json={"title": "Kontingent2", "filament": fname, "user": "anna"}, headers=maker)
    assert (r.status_code, r2.status_code) == ((201, 409) if n == 0 else (409, 409)), (n, r.status_code, r2.status_code)
    with A.db() as con:
        A.put_setting(con, "max_open", old[0] if old else "")
    with patch.object(A, "DEMO", True):
        assert anon.post("/api/v1/orders", json={"title": "x", "filament": fname}, headers=maker).status_code == 403


test_api_create_order()
print("API create ok")


def test_api_pickup():
    """Fork: Die Abholung verträgt sich mit API und Webhook (kein Zurücksetzen, Meldungen, Löschen)."""
    with A.db() as con:
        uid = con.execute("SELECT id FROM users WHERE name = 'ben'").fetchone()[0]
        con.execute("INSERT INTO api_tokens (name, hash, scopes, created) VALUES ('abholung', ?, 'orders:read orders:write', 'heute')",
                    (A.token_hash("ppp_abholung"),))
    oid = audit_order(uid)
    with A.db() as con:
        con.execute("UPDATE links SET status = 'gedruckt' WHERE id = ?", (oid,))
        A.put_setting(con, "webhook_url", "http://hook.invalid/x")
        A.put_setting(con, "webhook_events", "order.status")
        con.execute("DELETE FROM webhook_queue")
    auth, url = {"Authorization": "Bearer ppp_abholung"}, f"/api/v1/orders/{oid}/status"
    times = slots((soon, "18:00", "19:00"), (later, "17:00", "18:00"))

    def events():
        with A.db() as con:
            return [json.loads(r[0])["order"]["status"] for r in con.execute("SELECT body FROM webhook_queue ORDER BY id")]

    with patch.object(A, "start_webhook_worker"):   # nur vormerken, nicht zustellen
        assert admin.post(f"/entry/{oid}/windows", data=times).status_code == 302
        assert admin.post(f"/entry/{oid}/windows", data=times).status_code == 302
        assert events() == ["abholung"], "neue Zeiten sind kein Statuswechsel"
        for status in A.API_STATUSES:
            assert client().post(url, json={"status": status}, headers=auth).status_code == 409, status
        r = client().get("/api/v1/orders?status=abholung", headers=auth)
        assert r.status_code == 200 and oid in [o["id"] for o in r.get_json()["orders"]]
        assert admin.post(f"/entry/{oid}/status", data={"status": "abgeholt"}).status_code == 400, "noch kein Termin gewählt"
        with A.db() as con:
            assert con.execute("SELECT COUNT(*) FROM windows WHERE link_id = ?", (oid,)).fetchone()[0] == 2
            con.execute("UPDATE windows SET chosen = 1 WHERE id = (SELECT MIN(id) FROM windows WHERE link_id = ?)", (oid,))
        assert admin.post(f"/entry/{oid}/status", data={"status": "abgeholt"}).status_code == 302
        assert events() == ["abholung", "abgeholt"]
        assert client().post(url, json={"status": "gedruckt"}, headers=auth).status_code == 409
        assert admin.post(f"/entry/{oid}/status", data={"status": "gedruckt"}).status_code == 302
    with A.db() as con:
        assert not con.execute("SELECT 1 FROM windows WHERE link_id = ?", (oid,)).fetchone(), "zurückgesetzt: Zeiten weg"
        A.put_setting(con, "webhook_url", "")
        con.execute("DELETE FROM webhook_queue")


test_api_pickup()
print("API pickup ok")


def test_wartung():
    admin, friend = client(), client()
    login(admin, "admin", "adminpw")
    assert friend.get("/wartung").status_code == 302 and friend.post("/wartung", data={}).status_code == 403
    assert admin.get("/wartung").status_code == 200
    good = {"printer": "K2", "task": "Düse prüfen", "days": "30", "last": "2020-01-01"}
    for bad in ({"days": "0"}, {"days": "x"}, {"days": "99999"}, {"last": "2999-01-01"}, {"last": "gestern"}, {"task": " "}):
        assert admin.post("/wartung", data={**good, **bad}).status_code == 400, bad
    assert admin.post("/wartung", data=good).status_code == 302
    page = admin.get("/wartung").get_data(as_text=True)
    assert "Düse prüfen" in page and "Tage drüber" in page
    with patch.object(A.ntfy, "send") as send, A.app.test_request_context(), A.db() as con:
        A.put_setting(con, "ntfy_url", "https://ntfy.example/werkstatt")
        A.put_setting(con, "ntfy_mute", "")
        assert (A.maintenance_remind(con), A.maintenance_remind(con)) == (1, 0), "nur einmal erinnern"
        assert send.call_count == 1 and "Düse prüfen" in send.call_args.args[2]["message"]
        A.put_setting(con, "ntfy_url", "")
        tid = con.execute("SELECT id FROM maintenance").fetchone()[0]
    assert admin.post(f"/wartung/{tid}/erledigt", data={"note": "neue Düse"}).status_code == 302
    page = admin.get("/wartung").get_data(as_text=True)
    assert "in 30 Tagen" in page and "neue Düse" in page
    assert "Erledigt (1)" in page and "Überfällig (0)" in page, "Erledigtes wandert nach unten"
    with A.db() as con:   # 7 Tage Intervall, 3 Tage übrig → steht an
        con.execute("UPDATE maintenance SET days = 7, last = date('now', 'localtime', '-4 days')")
    assert "Steht an (1)" in admin.get("/wartung").get_data(as_text=True)
    assert admin.post(f"/wartung/{tid}", data={"days": "7", "last": "2020-01-01"}).status_code == 302
    with A.db() as con:
        assert tuple(con.execute("SELECT days, reminded FROM maintenance").fetchone()) == (7, 0)
    with A.app.test_request_context(), A.db() as con:   # stumm: fällig, aber keine Erinnerung
        assert friend.post(f"/wartung/{tid}/stumm").status_code == 403
        assert admin.post(f"/wartung/{tid}/stumm").status_code == 302
    with A.app.test_request_context(), A.db() as con:
        assert A.maintenance_remind(con) == 0
    assert "Wieder erinnern" in admin.get("/wartung").get_data(as_text=True)
    assert admin.post(f"/wartung/{tid}/stumm").status_code == 302
    with A.app.test_request_context(), A.db() as con:
        assert A.maintenance_remind(con) == 1
    assert admin.post(f"/wartung/{tid}/loeschen").status_code == 302
    all_models = [(b, m, d) for b, ms in A.PRESETS.items() for m, d in ms.items()]
    assert len(all_models) == 38 and all(len(d) == 9 and any(d) for _b, _m, d in all_models), "Liste unvollständig"
    assert admin.post("/wartung/vorlage", data={"model": "Creality|gibt es nicht"}).status_code == 400
    for _i in range(2):   # Vorlage legt nichts doppelt an; 0 (kein Filter) wird ausgelassen
        assert admin.post("/wartung/vorlage", data={"model": "Bambu Lab|A1"}).status_code == 302
    with A.db() as con:
        assert con.execute("SELECT COUNT(*) FROM maintenance WHERE printer = 'Bambu Lab A1'").fetchone()[0] == 8
        assert con.execute("SELECT COUNT(*) FROM maintenance_log").fetchone()[0] == 1
    # Filter und alle Aufgaben eines Druckers löschen
    for name in ("a", "b", "c"):
        r = admin.post("/wartung", data={"printer": "K2", "task": name, "days": "30", "last": ""})
        assert r.headers["Location"].endswith("drucker=K2"), "nach dem Anlegen beim neuen Drucker"
    page = admin.get("/wartung?drucker=K2").get_data(as_text=True)
    assert "Erledigt (3)" in page and "Alle Aufgaben von K2 löschen" in page
    assert page.count("data-hold") == 4 and "hold.js" in page, "Löschen nur durch Gedrückthalten"
    assert "Erledigt (11)" in admin.get("/wartung?drucker=unbekannt").get_data(as_text=True)
    with A.db() as con:
        tid = con.execute("SELECT id FROM maintenance WHERE printer = 'K2'").fetchone()[0]
    assert admin.post(f"/wartung/{tid}/stumm?drucker=K2").headers["Location"].endswith("drucker=K2"), "Filter bleibt"
    assert friend.post("/wartung/drucker/loeschen", data={"printer": "K2"}).status_code == 403
    assert admin.post("/wartung/drucker/loeschen", data={"printer": "K2"}).status_code == 302
    with A.db() as con:
        assert [tuple(r) for r in con.execute("SELECT printer, COUNT(*) FROM maintenance GROUP BY printer")] == [("Bambu Lab A1", 8)]


A.app.config["MAINTENANCE_WORKER"] = False
test_wartung()
print("Wartung ok")
