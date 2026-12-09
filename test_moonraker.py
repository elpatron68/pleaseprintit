"""Selbsttest für die Moonraker-Anbindung: python test_moonraker.py"""
from urllib.error import URLError

import moonraker as M

assert M.base_url(" http://192.168.1.50:4408/ ") == "http://192.168.1.50:4408"
assert M.base_url("https://drucker.local") == "https://drucker.local"
assert M.base_url("http://192.168.1.50:4408/moonraker") == "http://192.168.1.50:4408/moonraker"
assert M.base_url("http://k2.lan//x") is None and M.base_url("http://k2.lan/a/" + "-" * 50000 + "!") is None, "Pfad ohne Regex geprüft"
for bad in ("", "ftp://drucker", "http://user:pw@192.168.1.50", "http://192.168.1.50/?x=1",
            "http://192.168.1.50/#oben", "http://192.168.1.50/a b", "nicht eine adresse"):
    assert M.base_url(bad) is None, bad

assert M.gcode_name(3, r"..\Teil 1.gcode") == "auftrag-3-Teil_1.gcode"
assert M.gcode_name(3, "a.GCODE") == "auftrag-3-a.gcode"
assert M.gcode_name(3, "modell.stl") is None
assert M.gcode_name(3, "") is None

ctype, head, tail = M.upload_body("auftrag-3-teil.gcode")
body = head + b"G1 X0\n" + tail
assert ctype.startswith("multipart/form-data; boundary=")
assert b"name=\"root\"" in body and b"gcodes" in body and b"name=\"print\"" in body and b"\r\ntrue\r\n" in body
_, phead, ptail = M.upload_body("auftrag-3-teil.gcode", start=False)
parked = phead + ptail
assert b"\r\nfalse\r\n" in parked and b"\r\ntrue\r\n" not in parked
assert b'filename="auftrag-3-teil.gcode"' in body and body.endswith(b"--\r\n")
with_key = M._request("http://192.168.1.50:4408", "geheim", "/server/files/upload", data=body,
                      headers={"Content-Type": ctype}, method="POST")
assert with_key.get_header("X-api-key") == "geheim" and with_key.get_method() == "POST"
assert M._request("http://192.168.1.50:4408", "", "/server/info").get_header("X-api-key") is None

printing = {"result": {"status": {"print_stats": {"state": "printing", "filename": "alt.gcode"},
                                  "display_status": {"progress": 0.42}}}}
parsed = M.parse_status(printing)
assert parsed["state"] == "printing" and parsed["filename"] == "alt.gcode" and parsed["percent"] == 42
assert M.parse_status({"print_stats": {}})["state"] == "" and M.parse_status({"status": {}})["progress"] is None
assert M.parse_info({"result": {"moonraker_version": "v0.9.0", "klippy_state": "ready"}}) == {
    "version": "v0.9.0", "klippy": "ready"}
assert M.parse_info({"moonraker_version": "v1", "klippy_state": "shutdown"})["klippy"] == "shutdown"
assert M._message(b'{"error":{"message":"Already printing","traceback":"geheim"}}') == "Already printing"

calls = []
real_read = M._read


def busy_read(req, timeout):
    calls.append(req.full_url)
    assert "print_stats" in req.full_url and timeout == M.STATUS_TIMEOUT
    return printing


import os  # noqa: E402
import tempfile  # noqa: E402
gfile = os.path.join(tempfile.mkdtemp(), "a.gcode")
with open(gfile, "wb") as fh:
    fh.write(b"G1 X0\n" * 300_000)   # größer als ein Lese-Stück (1 MB): die Datei wird in Teilen geschickt
M._read = busy_read
try:
    M.upload("http://192.168.1.50:4408", "", "auftrag-1-a.gcode", gfile)
    raise SystemExit("laufender Druck darf nicht hochgeladen werden")
except M.PrinterError as err:
    assert err.code == "busy" and err.detail == "alt.gcode"
assert len(calls) == 1 and "upload" not in calls[0]
bodies = []


def park_read(req, timeout):
    if "print_stats" in req.full_url:
        return {"result": {"status": {"print_stats": {"state": "standby"}, "display_status": {"progress": 0}}}}
    assert req.get_header("X-api-key") == "k" and timeout == M.UPLOAD_TIMEOUT
    data = b"".join(req.data)
    assert int(req.get_header("Content-length")) == len(data), "Länge stimmt mit dem Gestreamten überein"
    bodies.append(data)
    return {"result": "ok"}


M._read = park_read
M.upload("http://192.168.1.50:4408", "k", "auftrag-1-a.gcode", gfile)
assert bodies and b"\r\nfalse\r\n" in bodies[-1] and b"\r\ntrue\r\n" not in bodies[-1]
assert b'filename="auftrag-1-a.gcode"' in bodies[-1] and b"G1 X0\n" * 300_000 in bodies[-1]


def roots_read(req, timeout):
    assert req.full_url.endswith("/server/files/roots")
    return {"result": [{"name": "gcodes", "path": "/usr/data/printer_data/gcodes"},
                       {"name": "config", "path": "/usr/data/printer_data/config"}]}


M._read = roots_read
assert M.gcode_root("http://192.168.1.50:4408", "") == "/usr/data/printer_data/gcodes"
M._read = lambda *_a, **_k: (_ for _ in ()).throw(M.PrinterError("offline"))
assert M.gcode_root("http://192.168.1.50:4408", "") == "/mnt/UDISK/printer_data/gcodes"


def offline(*_a, **_k):
    raise URLError("timed out")


M._read = real_read
M._open = offline
try:
    M._read(M._request("http://192.168.1.50:4408", "geheim", "/server/info"), 3)
    raise SystemExit("Ausfall muss ein Fehler sein")
except M.PrinterError as err:
    assert err.code == "offline" and "geheim" not in err.detail and "192.168" not in err.detail

M.forget()
M._read = lambda *_a, **_k: (_ for _ in ()).throw(M.PrinterError("offline"))
view = M.cached_status("http://192.168.1.50:4408", "")
assert view["configured"] and not view["ok"] and view["error"] == "offline"
M._read = lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("Cache nicht genutzt"))
assert M.cached_status("http://192.168.1.50:4408", "")["error"] == "offline"
assert M.cached_status("", "")["configured"] is False
print("OK")
