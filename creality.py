"""CFS-Fächer des Creality K2. Nur Standardbibliothek.

Moonraker kann das Fach nicht setzen: Ein Start über print=true übernimmt die letzte
Zuordnung oder Fach A. Creality Print schickt die Zuordnung an den WebSocket auf Port 9999
(colorMatch, danach multiColorPrint) und startet erst dann. Dieselbe Adresse wie Moonraker,
fester Port, keine Weiterleitung. Die „T1A“ in colorMatch ist das Werkzeug im G-code
(Werkzeug 1), nicht das physikalische Fach.
"""
import base64
import json
import logging
import os
import re
import socket
import struct
import threading
import time
import urllib.error
import urllib.request

import moonraker

log = logging.getLogger("creality")

PORT = 9999
CONNECT_TIMEOUT = 5
SLOT_WAIT = 4
BEGIN_WAIT = 3
CACHE_S = 15
VIDEO_WAIT = 6
VIDEO_TIMEOUT = 30
MAX_VIDEO = 100_000_000
_VIDEO_NAME = re.compile(r"^[0-9]+\.mp4$")
_LETTERS = "ABCD"
_COLOUR = re.compile(r"^;\s*filament_colour\s*=\s*(.+)$", re.I)
_TYPE = re.compile(r"^;\s*filament_type\s*=\s*(.+)$", re.I)
_TOOL = re.compile(r"^T(\d+)\b")
_HEX = re.compile(r"^[0-9A-Fa-f]{6}$")
_cache = {}
_lock = threading.Lock()


def _open(host):
    return socket.create_connection((host, PORT), CONNECT_TIMEOUT)


def extruder_id(extruder):
    """Werkzeug 1-basiert, wie Creality Print: 1 → T1A, 4 → T1D, 5 → T2A."""
    e = int(extruder) - 1
    if e < 0 or e > 15:
        return ""
    return f"T{e // 4 + 1}{_LETTERS[e % 4]}"


def slot_of(label):
    """'1D' oder 'T1D' → (Box 1, Material 3). Sonst None."""
    text = (label or "").strip().upper()
    if text.startswith("T"):
        text = text[1:]
    if len(text) != 2 or text[0] not in "1234" or text[1] not in _LETTERS:
        return None
    return int(text[0]), _LETTERS.index(text[1])


def colour(raw):
    """Creality schreibt '#0ffffff'. Daraus wird '#FFFFFF', sonst leer."""
    if not isinstance(raw, str):
        return ""
    text = raw.strip().lstrip("#")
    if len(text) < 6:
        return ""
    text = text[-6:]
    return "#" + text.upper() if _HEX.fullmatch(text) else ""


def parse_slots(info):
    """boxsInfo → belegte Fächer. state 0 ist leer, 1 manuell, 2 per RFID."""
    boxes = info.get("materialBoxs") if isinstance(info, dict) else None
    slots = []
    for box in boxes if isinstance(boxes, list) else []:
        if not isinstance(box, dict) or box.get("type") not in (0, None):
            continue
        box_id = box.get("id")
        if isinstance(box_id, str) and box_id.isdigit():
            try:
                box_id = int(box_id)
            except ValueError:
                continue
        if not isinstance(box_id, int) or not 1 <= box_id <= 4:
            continue
        for material in box.get("materials") or []:
            if not isinstance(material, dict) or material.get("state") == 0:
                continue
            mid = material.get("id")
            if isinstance(mid, str) and mid.isdigit():
                try:
                    mid = int(mid)
                except ValueError:
                    continue
            if not isinstance(mid, int) or not 0 <= mid <= 3:
                continue
            kind = material.get("type") if isinstance(material.get("type"), str) else ""
            name = material.get("name") if isinstance(material.get("name"), str) else ""
            percent = material.get("percent") if isinstance(material.get("percent"), int) else None
            raw = material.get("color") if isinstance(material.get("color"), str) else ""
            slots.append({
                "slot": f"{box_id}{_LETTERS[mid]}", "box": box_id, "material": mid,
                "type": kind.strip()[:40], "name": name.strip()[:80], "color": colour(raw),
                "color_raw": raw.strip()[:16], "percent": percent,
            })
    return slots


def filaments(data):
    """Farben aus dem G-code-Kopf und die tatsächlich benutzten Werkzeuge (T0 ist Werkzeug 1).
    data: Bytes oder eine geöffnete Datei (wird Zeile für Zeile gelesen, nicht ganz in den Speicher)."""
    colours, types, used = [], [], set()
    for raw in data.splitlines() if isinstance(data, bytes) else data:
        line = raw.decode("utf-8", "replace").strip()
        if m := _COLOUR.match(line):
            colours = [colour(part) for part in m.group(1).split(";")]
        elif m := _TYPE.match(line):
            types = [part.strip()[:40] for part in m.group(1).split(";") if part.strip()]
        elif m := _TOOL.match(line):
            try:
                number = int(m.group(1))
            except ValueError:
                continue
            if number < 16:
                used.add(number)
    if used:
        indexes = sorted(used)
    elif colours or types:
        indexes = list(range(min(16, max(len(colours), len(types)))))
    else:
        indexes = [0]
    tools = []
    for index in indexes:
        kind = types[index] if index < len(types) else ""
        tint = colours[index] if index < len(colours) else ""
        tools.append({"extruder": index + 1, "type": kind or "PLA", "color": tint})
    return tools


class _Closed(Exception):
    """Die Gegenseite hat den Socket zwischen zwei Rahmen geschlossen."""


class _Buf:
    """Socket mit Restpuffer. recv darf den Handshake und den ersten Rahmen zusammen liefern."""

    def __init__(self, sock):
        self.sock, self.buf = sock, bytearray()

    def recv(self, n):
        while len(self.buf) < n:
            try:
                chunk = self.sock.recv(4096)
            except TimeoutError:
                raise
            if not chunk:
                if self.buf:
                    raise moonraker.PrinterError("bad")
                raise _Closed()
            self.buf += chunk
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def take_until(self, marker):
        while marker not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk or len(self.buf) > 8192:
                raise moonraker.PrinterError("bad")
            self.buf += chunk
        head, _, rest = bytes(self.buf).partition(marker)
        self.buf = bytearray(rest)
        return head

    def sendall(self, data):
        self.sock.sendall(data)

    def settimeout(self, seconds):
        self.sock.settimeout(seconds)

    def close(self):
        self.sock.close()


def _exact(sock, n):
    return sock.recv(n)


def _client_frame(payload, opcode=1):
    """Client-Rahmen sind maskiert. opcode 1 ist Text, 10 die Antwort auf einen Ping."""
    mask = os.urandom(4)
    n = len(payload)
    head = bytearray([0x80 | opcode])
    if n < 126:
        head.append(0x80 | n)
    elif n < 65536:
        head.append(0x80 | 126)
        head += struct.pack("!H", n)
    else:
        head.append(0x80 | 127)
        head += struct.pack("!Q", n)
    head += mask
    return bytes(head) + bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


def _server_frame(sock):
    head = _exact(sock, 2)
    opcode, n = head[0] & 0x0F, head[1] & 0x7F
    if n == 126:
        n = struct.unpack("!H", _exact(sock, 2))[0]
    elif n == 127:
        n = struct.unpack("!Q", _exact(sock, 8))[0]
    if n > 2_000_000:
        raise moonraker.PrinterError("bad")
    mask = _exact(sock, 4) if head[1] & 0x80 else b""
    data = _exact(sock, n)
    if mask:
        data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
    return opcode, data, bool(head[0] & 0x80)


def _handshake(sock, host):
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall(
        f"GET / HTTP/1.1\r\nHost: {host}:{PORT}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
    status = sock.take_until(b"\r\n\r\n").split(b"\r\n", 1)[0]
    if b" 101 " not in status:
        raise moonraker.PrinterError("bad")


def talk(host, messages, until, wait):
    """Nachrichten schicken und Antworten sammeln. Ein heart_beat wird mit „ok“ beantwortet."""
    try:
        sock = _Buf(_open(host))
    except OSError:
        raise moonraker.PrinterError("offline") from None
    try:
        sock.settimeout(CONNECT_TIMEOUT)
        _handshake(sock, host)
        sock.settimeout(0.5)
        for msg in messages:
            sock.sendall(_client_frame(json.dumps(msg, separators=(",", ":")).encode()))
        seen, buf, deadline = {}, bytearray(), time.monotonic() + wait
        while time.monotonic() < deadline:
            try:
                opcode, data, fin = _server_frame(sock)
            except TimeoutError:
                continue
            except (_Closed, OSError):
                break
            if opcode == 8:
                break
            if opcode == 9:
                sock.sendall(_client_frame(data, opcode=0xA))
                continue
            if opcode == 1:
                buf = bytearray(data)
            elif opcode == 0:
                buf += data
            else:
                continue
            if not fin:
                continue
            text = bytes(buf).decode("utf-8", "replace")
            buf = bytearray()
            if text == "ok":
                continue
            try:
                msg = json.loads(text)
            except json.JSONDecodeError:
                continue
            if not isinstance(msg, dict):
                continue
            if msg.get("ModeCode") == "heart_beat":
                try:
                    sock.sendall(_client_frame(b"ok"))
                except OSError:
                    pass
                continue
            seen.update(msg)
            if until(seen):
                break
        return seen
    except moonraker.PrinterError:
        raise
    except (OSError, TimeoutError):
        raise moonraker.PrinterError("offline") from None
    finally:
        try:
            sock.close()
        except OSError:
            pass


def slots(host):
    """Belegte CFS-Fächer. Wirft PrinterError, wenn der Drucker nicht antwortet."""
    seen = talk(host, [{"method": "get", "params": {"boxsInfo": 1}}],
                lambda body: isinstance(body.get("boxsInfo"), dict), SLOT_WAIT)
    info = seen.get("boxsInfo")
    if not isinstance(info, dict):
        log.warning("CFS %s ohne Fächer", host)
        raise moonraker.PrinterError("bad")
    return parse_slots(info)


def cached_slots(host):
    """Fächer für die Auftragsseite. Ein Ausfall wird nicht zwischengespeichert."""
    if not host:
        return {"ok": False, "slots": []}
    now = time.monotonic()
    with _lock:
        hit = _cache.get(host)
        if hit and now - hit[0] < CACHE_S:
            return hit[1]
    try:
        view = {"ok": True, "slots": slots(host)}
    except moonraker.PrinterError as err:
        log.warning("CFS %s: %s", host, err.code)
        return {"ok": False, "slots": []}
    with _lock:
        _cache[host] = (time.monotonic(), view)
    return view


def forget():
    with _lock:
        _cache.clear()


def _failed(body):
    err = body.get("err")
    return isinstance(err, dict) and err.get("errcode") not in (0, None, "0", "")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_video_open = urllib.request.build_opener(_NoRedirect).open


def _gcode_name(entry):
    """gcodename, sonst das letzte Pfadstück von name."""
    gcode = entry.get("gcodename")
    if isinstance(gcode, str) and gcode.strip():
        return gcode.strip()
    name = entry.get("name")
    if isinstance(name, str):
        return name.replace("\\", "/").rsplit("/", 1)[-1]
    return ""


def pick_video(entries, print_file):
    """Neuester Eintrag, dessen G-code genau print_file ist. Sonst None."""
    best, best_start = None, -1
    if not print_file:
        return None
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or _gcode_name(entry) != print_file:
            continue
        video = entry.get("videoname")
        size = entry.get("size")
        if not isinstance(video, str) or not _VIDEO_NAME.fullmatch(video):
            continue
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0 or size > MAX_VIDEO:
            continue
        start = entry.get("starttime")
        if isinstance(start, bool) or not isinstance(start, (int, float)):
            start = 0
        if best is None or start >= best_start:
            best, best_start = entry, start
    return best


def videos(host):
    """elapseVideoList vom Drucker. Wirft PrinterError, wenn er nicht antwortet."""
    seen = talk(host, [{"method": "get", "params": {"reqElapseVideoList": 1}}],
                lambda body: isinstance(body.get("elapseVideoList"), list), VIDEO_WAIT)
    raw = seen.get("elapseVideoList")
    return raw if isinstance(raw, list) else []


def fetch_video(host, videoname, path):
    """MP4 von Port 80 in Stücken nach path schreiben (nicht in den Speicher). True bei Erfolg;
    sonst False und keine Datei. Keine Weiterleitung, höchstens MAX_VIDEO Bytes."""
    if (not isinstance(host, str) or not host or "/" in host or "@" in host
            or not _VIDEO_NAME.fullmatch(videoname or "")):
        return False
    url = f"http://{host}/downloads/video/{videoname}"
    ok = False
    try:
        with _video_open(url, timeout=VIDEO_TIMEOUT) as res, open(path, "wb") as out:
            if getattr(res, "status", 200) != 200:
                return False
            head = res.read(32)
            size = len(head)
            out.write(head)
            while size <= MAX_VIDEO and (chunk := res.read(1 << 20)):
                size += len(chunk)
                out.write(chunk)
            ok = b"ftyp" in head and 0 < size <= MAX_VIDEO
    except (OSError, urllib.error.HTTPError, urllib.error.URLError):
        ok = False
    finally:
        if not ok and os.path.exists(path):
            os.remove(path)
    return ok


def begin(host, path, tools, chosen, known):
    """Datei auf dem Drucker starten. chosen mappt Werkzeug → '1D' oder 'ext'."""
    if any(slot == "ext" for slot in chosen.values()):
        messages = [{"method": "set", "params": {"opGcodeFile": "printprt:" + path, "enableSelfTest": 0}}]
    else:
        listing = []
        for tool in tools:
            slot = known[chosen[tool["extruder"]]]
            listing.append({
                "id": extruder_id(tool["extruder"]),
                "type": tool["type"] or slot["type"] or "PLA",
                "color": slot["color_raw"] or slot["color"] or "#000000",
                "boxId": slot["box"], "materialId": slot["material"],
            })
        messages = [
            {"method": "set", "params": {"colorMatch": {"path": path, "list": listing}}},
            {"method": "set", "params": {"multiColorPrint": {"gcode": path, "enableSelfTest": 0}}},
        ]
    seen = talk(host, messages, _failed, BEGIN_WAIT)
    if _failed(seen):
        err = seen["err"]
        raise moonraker.PrinterError("http", str(err.get("value") or err.get("errcode")))
