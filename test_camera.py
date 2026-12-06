"""Selbsttest für die Kamera-Adresse und den Bildabruf: python test_camera.py."""
import http.server
import threading

import camera

assert camera.frame_url("") == ""
assert camera.frame_url("http://user:pw@192.168.1.5/bild") == ""
assert camera.frame_url("ftp://192.168.1.5/bild") == ""
assert camera.frame_url("http://192.168.1.5/bild#teil") == ""
assert camera.frame_url(" http://192.168.1.5:1984/api/frame.jpeg?src=k2 ") == \
    "http://192.168.1.5:1984/api/frame.jpeg?src=k2"
assert camera.leaf(r"gcodes/auftrag-3-teil.gcode") == "auftrag-3-teil.gcode"

JPEG = b"\xff\xd8\xff" + b"\0" * 8


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/redir"):
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1/weg")
            self.end_headers()
            return
        body = JPEG if self.path.startswith("/ok") else b"kein bild"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_a):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"
try:
    assert camera.fetch(base + "/ok") == JPEG
    assert camera.fetch(base + "/bad") is None
    assert camera.fetch(base + "/redir") is None
finally:
    server.shutdown()
print("OK")
