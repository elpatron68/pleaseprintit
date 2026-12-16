"""Selbsttest für die CFS-Zuordnung: python test_creality.py"""
import base64
import hashlib
import json
import socket
import struct
import threading

import creality as C

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
INFO = {"materialBoxs": [
    {"id": 1, "type": 0, "materials": [
        {"id": 0, "state": 0, "type": "PLA", "name": "Leer", "color": "#0000000"},
        {"id": 3, "state": 2, "type": "PLA", "name": "Orange", "color": "#0ff8800", "percent": 80},
        {"id": 1, "state": 1, "type": "PETG", "name": "Pink", "color": "#0ff69b4"},
    ]},
    {"id": 0, "type": 1, "materials": [
        {"id": 0, "state": 1, "type": "PLA", "name": "Extern", "color": "#0000000"}]},
]}

assert C.extruder_id(1) == "T1A" and C.extruder_id(4) == "T1D" and C.extruder_id(5) == "T2A"
assert C.extruder_id(0) == "" and C.slot_of("1D") == (1, 3) and C.slot_of("T1A") == (1, 0)
assert C.slot_of("ext") is None and C.slot_of("9Z") is None
assert C.colour("#0ff8800") == "#FF8800" and C.colour("nicht") == ""

slots = C.parse_slots(INFO)
for invalid in ("²", "9" * 5000):
    assert C.parse_slots({"materialBoxs": [{"id": invalid, "materials": []}]}) == []
    assert C.parse_slots({"materialBoxs": [{"id": "1", "materials": [{"id": invalid, "state": 1}]}]}) == []
assert [s["slot"] for s in C.parse_slots({"materialBoxs": [{"id": "1", "materials": [{"id": "0", "state": 1}]}]})] == ["1A"]
assert [s["slot"] for s in slots] == ["1D", "1B"]
assert slots[0]["color"] == "#FF8800" and slots[0]["material"] == 3 and slots[0]["percent"] == 80
assert slots[1]["type"] == "PETG" and slots[1]["color"] == "#FF69B4"

plain = C.filaments(b"G1 X0\n")
assert plain == [{"extruder": 1, "type": "PLA", "color": ""}]
two = C.filaments(b"; filament_colour = #111111;#222222\n; filament_type = PLA;PETG\nT0\nT1\nG1 X1\n")
assert two == [{"extruder": 1, "type": "PLA", "color": "#111111"},
               {"extruder": 2, "type": "PETG", "color": "#222222"}]
assert C.filaments(b"; filament_colour = #aabbcc;#ddeeff\n")[1]["color"] == "#DDEEFF"
assert C.filaments(b"; das ist T0 im Kommentar\nT3\n")[0]["extruder"] == 4
assert C.filaments(b"T" + b"9" * 5000 + b"\nT3\n")[0]["extruder"] == 4
import io  # noqa: E402
assert C.filaments(io.BytesIO(b"; filament_colour = #111111;#222222\r\n; filament_type = PLA;PETG\r\nT0\r\nT1\r\n")) == two, \
    "geöffnete Datei wird Zeile für Zeile gelesen, auch mit CRLF-Zeilenenden"


def _read(pull):
    head = pull(2)
    n = head[1] & 127
    if n == 126:
        n = struct.unpack("!H", pull(2))[0]
    elif n == 127:
        n = struct.unpack("!Q", pull(8))[0]
    mask = pull(4)
    data = bytes(b ^ mask[i & 3] for i, b in enumerate(pull(n)))
    return head[0] & 15, data


def _send(conn, text):
    payload = text.encode()
    head = bytes([0x81, len(payload)]) if len(payload) < 126 else bytes([0x81, 126]) + struct.pack("!H", len(payload))
    conn.sendall(head + payload)


def serve(reply):
    """Minimaler Drucker: Handshake, heart_beat, dann die Antworten von reply(text)."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    got = []

    def run():
        conn, _ = srv.accept()
        conn.settimeout(1)
        pending = bytearray()

        def pull(n):
            while len(pending) < n:
                chunk = conn.recv(4096)
                if not chunk:
                    raise OSError("zu")
                pending.extend(chunk)
            out = bytes(pending[:n])
            del pending[:n]
            return out

        try:
            while b"\r\n\r\n" not in pending:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                pending.extend(chunk)
            head, _, rest = bytes(pending).partition(b"\r\n\r\n")
            pending[:] = rest
            key = head.split(b"Sec-WebSocket-Key: ", 1)[1].split(b"\r\n", 1)[0].decode()
            accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest())
            conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                         b"Sec-WebSocket-Accept: " + accept + b"\r\n\r\n")
            _send(conn, '{"ModeCode":"heart_beat"}')
            while True:
                _op, data = _read(pull)
                text = data.decode()
                if text == "ok":
                    continue
                got.append(text)
                for item in reply(text):
                    _send(conn, item)
                if "multiColorPrint" in text or "opGcodeFile" in text:
                    break
        except OSError:
            pass
        finally:
            conn.close()
            srv.close()

    threading.Thread(target=run, daemon=True).start()
    return srv.getsockname()[1], got


def reply(text):
    if "boxsInfo" in text:
        return [json.dumps({"boxsInfo": INFO})]
    if "colorMatch" in text:
        return [json.dumps({"err": {"errcode": 0, "key": 0, "value": ""}})]
    if "multiColorPrint" in text or "opGcodeFile" in text:
        return [json.dumps({"printFileName": "auftrag.gcode", "err": {"errcode": 0}})]
    return []


def use(reply):
    port, got = serve(reply)
    C._open = lambda host: socket.create_connection(("127.0.0.1", port), 3)
    return got


real_open = C._open
C.forget()
C.BEGIN_WAIT = 0.4
try:
    got = use(reply)
    found = C.slots("printer.local")
    assert [s["slot"] for s in found] == ["1D", "1B"]
    assert any("boxsInfo" in text for text in got)
    known = {s["slot"]: s for s in found}
    got = use(reply)
    C.begin("printer.local", "/mnt/UDISK/printer_data/gcodes/auftrag-1-teil.gcode",
            two, {1: "1B", 2: "1D"}, known)
    sent = [json.loads(text) for text in got if text.startswith("{")]
    match = next(item["params"]["colorMatch"] for item in sent if "colorMatch" in item.get("params", {}))
    assert match["path"].endswith("/auftrag-1-teil.gcode")
    assert match["list"][0] == {"id": "T1A", "type": "PLA", "color": "#0ff69b4", "boxId": 1, "materialId": 1}
    assert match["list"][1]["id"] == "T1B" and match["list"][1]["materialId"] == 3
    assert match["list"][1]["type"] == "PETG" and match["list"][1]["color"] == "#0ff8800"
    start = next(item["params"]["multiColorPrint"] for item in sent if "multiColorPrint" in item.get("params", {}))
    assert start["gcode"] == match["path"] and start["enableSelfTest"] == 0
    got = use(reply)
    C.begin("printer.local", "/mnt/UDISK/printer_data/gcodes/aussen.gcode", plain, {1: "ext"}, {})
    assert any("opGcodeFile" in text and "printprt:" in text and "aussen.gcode" in text for text in got)
finally:
    C._open = real_open
    C.BEGIN_WAIT = 3
    C.forget()


def refuse(text):
    if "colorMatch" in text or "multiColorPrint" in text:
        return [json.dumps({"err": {"errcode": 121, "key": 121, "value": "Fach leer"}})]
    return reply(text)


use(refuse)
try:
    try:
        C.begin("printer.local", "/mnt/a.gcode", plain, {1: "1D"}, {"1D": slots[0]})
        raise SystemExit("Fehlercode muss den Start ablehnen")
    except C.moonraker.PrinterError as err:
        assert err.code == "http" and err.detail == "Fach leer"
finally:
    C._open = real_open


def mute(_text):
    return []


C.SLOT_WAIT = 0.3
use(mute)
try:
    try:
        C.slots("printer.local")
        raise SystemExit("ohne Fächer muss ein Fehler kommen")
    except C.moonraker.PrinterError as err:
        assert err.code == "bad"
    assert C.cached_slots("printer.local") == {"ok": False, "slots": []}
finally:
    C._open = real_open
    C.SLOT_WAIT = 4
    C.forget()

opens = []
real_open = C._open


def counting(host):
    opens.append(host)
    raise OSError("weg")


C._open = counting
assert C.cached_slots("") == {"ok": False, "slots": []}
assert C.cached_slots("weg")["ok"] is False and opens == ["weg"]
C._open = real_open

# Zeitraffer: passender G-code, neuester Treffer, ungültige Einträge fallen weg
JOB = "auftrag-1-teil.gcode"
OLD = {"gcodename": JOB, "videoname": "10.mp4", "size": 20, "starttime": 10}
NEW = {"gcodename": JOB, "videoname": "30.mp4", "size": 20, "starttime": 30}
OTHER = {"gcodename": "fremd.gcode", "videoname": "99.mp4", "size": 20, "starttime": 99}
LEAF = {"name": "/mnt/UDISK/printer_data/gcodes/" + JOB, "videoname": "20.mp4", "size": 20, "starttime": 20}
assert C.pick_video([OLD, LEAF, NEW, OTHER], JOB)["videoname"] == "30.mp4"
assert C.pick_video([LEAF], JOB)["videoname"] == "20.mp4"
assert C.pick_video([OTHER], JOB) is None
assert C.pick_video([{"gcodename": JOB, "videoname": "ordner/10.mp4", "size": 20, "starttime": 1}], JOB) is None
assert C.pick_video([{"gcodename": JOB, "videoname": "10.mp4", "size": 0, "starttime": 1}], JOB) is None
assert C.pick_video([{"gcodename": JOB, "videoname": "10.mp4", "starttime": 1}], JOB) is None
assert C.pick_video([{"gcodename": JOB, "videoname": "10.mp4", "size": C.MAX_VIDEO + 1, "starttime": 1}], JOB) is None
assert C.pick_video("kein liste", JOB) is None

MP4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8


class _Body:
    def __init__(self, data, status=200):
        self.data, self.status = data, status

    def read(self, n):
        out, self.data = self.data[:n], self.data[n:]
        return out

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


opened = []


def fake_open(url, timeout):
    opened.append((url, timeout))
    if url.endswith("/302.mp4"):
        raise urllib.error.HTTPError(url, 302, "weg", hdrs=None, fp=None)
    if url.endswith("/10.mp4"):
        return _Body(MP4)
    if url.endswith("/12.mp4"):
        return _Body(b"\x00" * 24 + b"ftyp" + b"x" * 40)
    return _Body(b"kein video")


import os  # noqa: E402
import tempfile  # noqa: E402
import urllib.error  # noqa: E402
real_video_open, real_max = C._video_open, C.MAX_VIDEO
C._video_open = fake_open
vid = os.path.join(tempfile.mkdtemp(), "v.mp4")
try:
    assert C.fetch_video("printer.local", "10.mp4", vid) is True and open(vid, "rb").read() == MP4
    assert opened[-1] == ("http://printer.local/downloads/video/10.mp4", C.VIDEO_TIMEOUT)
    os.remove(vid)
    for host, name in (("printer.local", "11.mp4"), ("printer.local", "nein.mp4"), ("printer.local", "../10.mp4"),
                       ("boese/host", "10.mp4"), ("printer.local", "302.mp4")):
        assert C.fetch_video(host, name, vid) is False and not os.path.exists(vid), (host, name)
    C.MAX_VIDEO = 8
    assert C.fetch_video("printer.local", "12.mp4", vid) is False and not os.path.exists(vid), "zu groß: Datei wieder weg"
finally:
    C._video_open = real_video_open
    C.MAX_VIDEO = real_max


def video_reply(text):
    if "reqElapseVideoList" in text:
        return [json.dumps({"elapseVideoList": [OLD, OTHER]})]
    return []


use(video_reply)
try:
    assert C.videos("printer.local")[0]["videoname"] == "10.mp4"
finally:
    C._open = real_open
print("OK")
